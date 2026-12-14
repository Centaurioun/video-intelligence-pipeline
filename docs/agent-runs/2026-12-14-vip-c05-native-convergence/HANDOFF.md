# UNI-H3-C05 Candidate Handoff

**Run:** `VIP-EX-099`
**Lane:** `UNI-H3-C05`
**Status:** Source candidate independently reviewed `PASS`; published in OPEN/DRAFT PR [#375](https://github.com/Centaurioun/video-intelligence-pipeline/pull/375); Principal Architect acceptance pending. This document includes a post-review clarification of the test selector and is being committed as a documentation-only follow-up.
**Worktree:** `/Users/yusuf/.codex/worktrees/d70d/video-intelligence-pipeline`
**Branch:** `codex/vip-c05-native-discovery-convergence-20261214`
**BASE_SHA:** `a0a4d391a32307dfccc645b4543f6765e3713ffa`
**BASE_TREE:** `4eebde26b80642708b6a20c5e3de86b4ad28d4e9`
**Source/test commit:** `682a7f33150a20c5b62827bbef0babbde7eb7c78` / tree `195e60818c2e3e713057fd3a369307055710f941`; exact parent/base is `BASE_SHA` above. The source/test commit is signed and its branch was pushed. The only follow-up change is this evidence correction under the same authorized documentation directory.

## Scope and changes

- `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` — adds a Personal Local mode within the existing `.search` / Discover route; `DiscoveryModel` owns query, hits, accepted backend query/snapshot/compatibility identities, request/context fencing, selection, and use of the existing shared bridge and player slot. A→B→A mode changes and query/context changes invalidate presentation identity, while shared busy state remains occupied until the active typed client call completes.
- `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift` — adds passive hit card/row and inspector detail views. Ineligible hits remain inspectable; the playback action is disabled unless the hit is binding eligible and has a unique occurrence/revision pair.
- `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift` — adds focused Discover-owner, stale completion, drain/admission, capability, identity preservation, and playback ownership tests.
- `docs/agent-runs/2026-12-14-vip-c05-native-convergence/plan.md` — implementation and verification record.

No Python wire/source, other app route, dependency, lockfile, or build-system path changed. The existing Dense, Hybrid, and Video modes remain under Workspace mode; Personal Local is not a new top-level route. The same `AdaptiveWorkspaceSplit`, focus and inspector composition renders both modes. The standalone Personal Local model/view remain for their existing tests and are not instantiated from the app’s Discover view.

## Contract and interface deltas

- Consumed C02 design/plan as published at `da14c06b886777909a8c82ee44217d90dc2edb79`, plus the post-binding EX-099 C05 packet from Root.
- Internal Swift additions: `DiscoverSearchMode`, `PersonalLocalSearchAcceptance`, and `DiscoveryModel` Personal Local state/actions. No Python or transport schema/interface changes.
- Search accepts only exact submitted query and digest plus nonempty backend `query_id`, `snapshot_sha256`, and `compatibility_sha256`; these identities and typed hit evidence are retained in the shared model.
- Playback forwards exact occurrence ID and source revision ID through the existing `PersonalLocalDiscoveryClient`, validates the existing resolver response, and binds only the existing shared player. Tests inject an empty `AVPlayer`; they do not open a source or establish playback success.
- No open implementation Problem IDs. No new external or shared wire contract was produced.

## TDD and verification

Tests were added before implementation. The initial focused test command failed at Swift compilation because the new Discover-owner APIs did not yet exist. This was a compile-level RED; **no behavioral runtime RED was observed**. After implementation:

- `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter 'PersonalLocalDiscoveryTests|WorkspacePresentationTests'` — **45 passed, 0 failed**.
- Worker command `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests --skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` — **79 passed, 0 failed**. The supplied `--skip` selector did not match any current test name, so it did not exclude a test.
- Root follow-up `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests` — **79 passed, 0 failed**.
- `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests/testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange` — **1 passed, 0 failed** (Root follow-up). This test injects `ControlledBridgeChild`, an in-memory `BridgeChildController`; it does not launch a Python process or fixture.
- `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests` — **PASS**.
- Worker package command with the mismatched `--skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` selector — **178 passed, 0 failed, 7 skipped**; the actual configuration-restart test was included.
- Root follow-up `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests` — **178 passed, 0 failed, 7 skipped**. The seven skipped tests are physical process qualification tests guarded by absent one-use fixture reservations.
- `git diff --check` — **PASS**.

The previously recorded skip selector `BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` matches no current test name. It did not exclude a test. The actual test is `testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange`; it uses injected `ControlledBridgeChild` and is in-memory. Root reran that exact test (1/1 PASS). It launched no Python process. The seven package-suite skips remain the separate physical process qualification tests guarded by absent one-use fixture reservations.

No app/GUI launch, Python fixture or child process, actual media access/playback, protected archive access, model load, provider call, or production operation occurred. Runtime/UI behavior and real playback remain `NOT_OBSERVED`. The earlier mistaken skip selector and its correction are recorded here; the seven physical-process skips are separate.

## Git and synchronization state

- C05 branch `codex/vip-c05-native-discovery-convergence-20261214` contains signed source/test commit `682a7f33150a20c5b62827bbef0babbde7eb7c78`; it is published and matches remote at that source candidate.
- Draft PR #375 is open against accepted integration branch `codex/vip-c03-c04-integration-20261214` at base `a0a4d391a32307dfccc645b4543f6765e3713ffa`; PR was verified OPEN/DRAFT/MERGEABLE.
- Independent exact-source review PASS: native thread `01a2751e-2fa7-7a61-b97d-b34a6f582be4`, Luna/medium, exact source candidate/tree/base above. Review was static; test/build/runtime/UI/media/playback were not independently reproduced.
- Post-push `scripts/verify-workspace.sh --mode feature-worktree --expected-head 682a7f33150a20c5b62827bbef0babbde7eb7c78 --require-pushed` passed, with external reference-pack integrity `SKIPPED / NOT_OBSERVED` because source checkouts are absent. Commit-range Gitleaks found no leaks.
- Local and remote `main` remain equal at `8b726fdb38835b808deddf6a654b22575abb3889`; B02 and PR #373 were not modified or merged.

## Parent disposition needed

Principal Architect acceptance remains pending. D01 and E03 remain unreleased. The source candidate and its review are complete; no code change followed the reviewed source commit.

## EX-102 bounded correction

- Signed correction implementation commit: `4841b25b5e0698100a1253a7fb1517432b17221d`, tree `3c0e5511d55c40558e63631e4afa3d8c2b02bc8c`; pushed to the existing C05 execution branch and verified equal to the fetched remote ref. PR #375 remains the review route.
- Base source candidate retained unchanged: `682a7f33150a20c5b62827bbef0babbde7eb7c78` (tree `195e60818c2e3e713057fd3a369307055710f941`). Work started from `d3194f473826a5586f236e9a07a5a6881334517f` (tree `900916a352fde25da6e993f257a820fdd1ca6f92`).
- F01 trace: `src/vip_fvs/bridge.py::_search_personal_local_library` returns operation, query ID, snapshot digest, query digest, compatibility digest, and hits for `OK` and `NO_MATCH`; it does not return a query echo. `BridgeContracts.swift` requires these backend identities/digests, not `query`. `VIPDesktopApp.swift::decodePersonalLocalSearchResponse` permits an omitted echo, rejects a present mismatch, and validates envelope/request identity, submitted query digest, and hit constraints. The mounted `DiscoveryView` displays `model.personalLocalHits`, selected detail and selection through the Personal Local hit presentation, whose actions call `DiscoveryModel`.
- Behavioral RED captured on pre-correction code using `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex102-c05-tests --filter 'BridgeEnvelopeTests/testDiscoverModel|PersonalLocalDiscoveryTests/testDiscoverModeRoundTrip|PersonalLocalDiscoveryTests/testDiscoverOwnerRejectsSamePresentationID'`: **5 tests, 16 assertion failures**. The injected in-memory controller delivered typed C03 `OK`/`NO_MATCH` responses without echo, which C05 rejected; Workspace state survived mode changes; same-ID altered revision/eligibility values replaced selection and reached playback admission. This EX-102 behavioral RED is distinct from the original EX-099 chronology (`BEHAVIORAL_RED_NOT_OBSERVED`), which remains unchanged.
- EX-104 acceptance predicates rechecked with three focused tests: actual typed C03 no-echo `OK` and `NO_MATCH` accepted and explicit mismatched echo rejected in the three `testDiscoverModel...` regressions; existing `testCapabilityPromotionRequiresValidatedResponseEvidence` rejected a syntactically valid but wrong query digest and did not promote capability; Workspace roundtrip and same-ID source revision/eligibility regressions each passed. Combined exact selector run: **3 passed, 0 failed**.
- Fixes: accept an absent optional query echo while retaining digest/backend identity checks and record the captured submitted query; invalidate shared Workspace result/selection/player presentation on Discover mode transitions; require the supplied Personal Local hit to equal the exact current accepted value before selection or playback admission.
- Focused GREEN with the same command: **5 passed, 0 failed**. Full package: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex102-c05-tests` — **183 passed, 0 failed, 7 skipped**. Seven skips are physical-process qualification tests guarded by absent one-use reservations; no physical fixture/process was launched. `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex102-c05-tests` — **PASS**.
- `bash scripts/verify-workspace.sh --feature-worktree --expected-head d3194f473826a5586f236e9a07a5a6881334517f` — **PASS**, one reference-pack source/map integrity check `SKIPPED / NOT_OBSERVED` because external sources are absent. Development source authorization is reported `DISABLED_BY_OWNER`; tracked-file high-confidence secret scan had no matches. A high-confidence credential-pattern scan over the complete working diff also had no matches.
- No Python production, C03 decoder/transport/lifecycle, dependency, N4 route/layout, app launch, physical fixture, actual media, model/provider, or archive path was changed or exercised. Runtime UI and actual media playback remain `NOT_OBSERVED`; tests use synthetic identities and an injected in-memory bridge controller.
