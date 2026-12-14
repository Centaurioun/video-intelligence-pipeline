# UNI-H3-D01 Combined Focused Synthetic Qualification Receipt

**Run:** VIP-EX-107 (resumed after EX-109 worktree recovery)

**Task:** UNI-H3-D01

**Disposition:** `FOCUSED_SYNTHETIC_QUALIFICATION_PASS_WITH_LIMITATIONS`

**Authority:** `D01_EXECUTION_AUTHORIZED=TRUE`; `D01_PRODUCT_SOURCE_WRITES_AUTHORIZED=FALSE`; `ACTUAL_PROCESS_EXECUTION_AUTHORIZED=FALSE`; `OPERATIONAL_QUALIFICATION_ESTABLISHED_BY_D01=FALSE`.

## Candidate and binding

- Exact candidate/base: `fffa0966c7aad42bf731fb36da5934a0548c4a2d`.
- Tree: `df5c45de28ae0a6281fdfa38a0cf652658a799f9`.
- Branch: `codex/vip-d01-integrated-qualification-20261214`.
- Worktree: `/Users/yusuf/.codex/worktrees/fc64/video-intelligence-pipeline`.
- The EX-109 recovery binding was independently observed: clean status, exact branch/HEAD/tree, expected repository top-level, worktree Git directory and common directory. `git worktree list --porcelain` showed this path as the holder of the D01 branch. The assigned D01 receipt directory did not exist before this write. Product-source writes were not made.
- Governance instructions and current unified handoff, progress, EX-001 read-only receipts, portfolio plan, and native thread runbook were read from governance commit `fba1f36ffb121520a8a4fb8f434bbb8be7a84cd0` without merging/copying it into the product tree. Current operational state in those records identifies the C03/C04 integration at `a0a4d391a32307dfccc645b4543f6765e3713ffa` / tree `4eebde26b80642708b6a20c5e3de86b4ad28d4e9`, C05 correction frozen at this D01 base, and D01/E03 independently released by the later task directives.

## Toolchain and selector safety

- `xcode-select -p`: `/Applications/Xcode.app/Contents/Developer`.
- `xcodebuild -version`: Xcode `27.2`, build `27B52`.
- `xcrun --find swift`: `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swift`.
- `xcrun swift --version`: Apple Swift `6.4.2`, target `arm64-apple-macosx27.0.0`, matching the C03 run record's Xcode/Swift identity. The unqualified `swift --version` resolved a different Swift (`6.3.3`); all D01 test commands deliberately used `xcrun swift` from the selected Xcode toolchain.
- Before tests, the seven `BridgeProcessQualificationTests` physical cases were enumerated. Their bodies use `PhysicalFixtureAdmission.isAdmitted`; D01 excluded that suite entirely. C03's accepted record reports the cumulative physical reservation allocation exhausted at 14/14. No reservation was read, consumed, or changed.
- The selected configuration-restart test is exactly `BridgeEnvelopeTests/testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange`; the accepted C05 record identifies its injected `ControlledBridgeChild` as in-memory. It does not start Python or a fixture.

## Evidence reused and why

- **C02 design and plan:** read from `da14c06b886777909a8c82ee44217d90dc2edb79`. They require one N4 Discover shell, one `DiscoveryModel` query/identity owner, one serialized `PythonBridge`, one playback/player owner, exact occurrence/revision playback identity, and preservation of N4 navigation/layout/focus/inspector and legacy operation contracts. D01 used these as the review oracle; C02 itself is design evidence, not qualification.
- **C03/C04 integration:** exact integrated source base `a0a4d391...` was already the parent of the C05 source candidate. The C03 final run record and integration handoff were reused for typed envelope, transport, drain, startup-context, and C04 DTO/view contract provenance. Reuse is limited to the source/test and recorded evidence identities; D01 independently reran focused integration-sensitive tests below. The C03 physical history was used only to confirm the exhausted reservation boundary, not as a D01 runtime result.
- **C05 correction:** `docs/agent-runs/2026-12-14-vip-c05-native-convergence/HANDOFF.md` records the exact same source candidate and EX-102/104 corrections, including no-echo typed success acceptance, query digest checks, mode/context invalidation, exact-hit selection, and the in-memory restart test. Prior tests/build were not substituted for D01's independent test runs.
- **R279/N4:** R279 portfolio acceptance and current N4 source were used to inspect the retained typed Personal Local contract and route/presentation behavior. No R279 or N4 route source was changed by the C05 candidate; the D01 tests cover the shared state contracts, not a launched UI.

## Focused qualification run and results

Scratch output was isolated at `/tmp/vip-ex107-d01-tests`. No Python tests were needed because the selected contracts and changed integration were Swift-side and the source review found no Python/backend contract change.

1. `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex107-d01-tests --filter 'WorkspacePresentationTests|DiscoveryQueryPresentationTests|ResearchFocusPresentationTests|LibraryPageStateTests|SharedRetrievalTests|PersonalLocalDiscoveryTests'` — **73 passed, 0 failed**. This selected the presentation/query/focus/page/retrieval and Personal Local model suites.
2. `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex107-d01-tests --filter 'BridgeEnvelopeTests/(testDiscoverModelAcceptsActualTypedOKResponseWithoutQueryEcho|testDiscoverModelAcceptsActualTypedNoMatchResponseWithoutQueryEcho|testDiscoverModelRejectsActualTypedResponseWithMismatchedQueryEcho|testAggregateResponseDecodesNestedPayloadAndPreservesIntegerPTS|testAggregateResponseRejectsDuplicateKeysBeforeDecoding|testPythonBridgeRejectsOversizedSplitAndBufferedRecordsThroughInjectedTransport|testCommonResponseContractRejectsMissingAndContradictorySuccessResults|testSourceIdentityPlaybackRequiresOccurrenceRevisionPairBeforeWrite|testValidatedAggregateResponsePromotesOnlyLatestQueryAndContextInvalidatesAcceptance|testStaleAggregateCompletionCannotPromoteAndDuplicateCompletionIsIgnored|testCapabilityPromotionRequiresValidatedResponseEvidence|testAggregatePlaybackRequiresTheExactOccurrenceRevisionPair|testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange)'` — **13 passed, 0 failed**.

Total independently executed: **86 tests passed, 0 failed**. The selected tests use synthetic response data and injected test transports/controllers. Compilation emitted non-fatal pre-existing Swift warnings in test sources (unused `try?`, weak local mutability, and XCTest sendability captures); no test or build failure resulted. No full Swift suite was run.

## Independent source and contract review

- `WorkspacePresentation` retains N4's gallery/discovery/research layout preferences and inspector sizing. `WorkspaceSection` retains the Library, Discover, Collections, Index & System, and Settings destinations; the search section title remains “Discover”. `DiscoveryView` has a single model-backed route composition and places Personal Local within the existing search workspace.
- `DiscoveryQueryPresentation` binds pending/accepted state to request UUID, retrieval mode, and startup context, and clears both on invalidation. `ResearchFocusPresentation` activates only for Discover in Research layout. `LibraryPageState` validates page boundaries, totals, count limits, and integer overflow; `LibraryPagePresentation` clears page selection/preview on context invalidation.
- Shared retrieval remains in `DiscoveryModel`. Source inspection shows one model-owned bridge and operation state, one published player with a `PlaybackPresentationOwner`, and C05 Personal Local search/playback paths routed through that model. Mode/settings changes invalidate identities; stale completions must match the active presentation, startup context/configuration, mode context, submitted query, and mode before state is accepted. `isWorking` remains associated with the active operation until its owning call completes.
- Personal Local acceptance requires nonempty query/snapshot/compatibility identities and matching submitted-query digest. An optional query echo may be absent as the backend contract requires; a present mismatched echo is rejected. Selection/playback requires the exact current hit value. Playback requires binding eligibility and a unique occurrence/revision pair, transmits both values, validates the response identity/custody, and binds through the shared player owner.
- `BridgeContracts` still requires `source_revision_id` for source identity playback. Selected envelope tests independently exercised request/envelope mismatch-related acceptance, duplicate JSON rejection, exact integer PTS preservation, missing/contradictory success payload rejection, oversized injected records, stale/duplicate completion rejection, and capability promotion only from validated evidence.
- No substantive contract defect was found in this focused scope. D01 did not independently prove app GUI behavior, process lifecycle under a real child, actual media playback, backend authorization, model inference, or archive behavior.

## E03 findings that bound D01 claims (VIP-EX-111)

These source-verified findings exclude two predicates from D01; they do not invalidate the unrelated focused C03/C04/C05 predicates above.

- **Production Collections response compatibility — `NOT_ESTABLISHED`, excluded.** E03 reports that the production Python `collection_list` response contains `status` and `collections`, while Swift's operation validator requires `total` and `offset`. D01 did not invoke production Python or run an end-to-end mounted Collections request. Therefore D01 makes no claim that this valid production response passes Swift validation or reaches the mounted Collections presentation. No E03 tests were repeated.
- **Full E02 Library scope projection — `NOT_ESTABLISHED`, excluded.** D01's selected `LibraryPageStateTests` covered accepted/mismatched page totals and offsets and context invalidation; `WorkspacePresentationTests/testLibraryPageFilterMatchesOnlyIdentityAndAvailabilityAndCanClear` covered the current page filter; the selected source identity test covered the occurrence/revision pair. These do not verify decoding or consuming E02 `scope.basis`, `known_entry_count`, or `archive_coverage_state`. D01 therefore does not claim full E02 scope projection. No E03 implementation tests were repeated.
- These exclusions are coverage boundaries, not D01 regressions. The synthetic result, stale-operation, playback identity, N4 presentation-state, and shared-owner observations remain tied to the exact C05 candidate and their selected tests.

## Limits, invalidation, and process statement

- **No operational qualification:** D01's `OPERATIONAL_QUALIFICATION_ESTABLISHED_BY_D01=FALSE`. There was no app launch, Python/bridge child launch, physical fixture launch, media access/playback, model load, provider request, archive access, or production operation. XCTest itself ran only the authorized model-free selections.
- The seven reservation-guarded physical tests remain excluded; no physical reservation was used. C03's 14/14 cumulative allocation remains closed.
- The 86 tests establish focused synthetic behavior on this exact integrated candidate only. UI rendering and original playback remain `NOT_OBSERVED`; the C03 recorded physical evidence remains historical bounded evidence and is not promoted by D01.
- No defect was found in D01's unaffected C03/C04/C05 focused scope. The E03 findings narrow the two predicates above only; no other selected evidence was invalidated. E03 may continue independently under its own release and ownership.
- **No-product-source-change statement:** this D01 lane changed only this assigned documentation receipt. D01 does not authorize product-source changes.

## Signature and publication

The initial receipt checkpoint `6ca935f654d5338e727c247481973d8ed1c9eedd` has a valid Git signature (`G`) and was published. The signed follow-up `fad9b0b18116219584ab16a05bc63c4a5ce94eaa` records the publication readback of the initial checkpoint and adds no qualification evidence. VIP-EX-111's two E03 scope exclusions are recorded in this documentation-only update. This receipt requests Principal Architect acceptance; it does not self-accept D01 or establish operational qualification.
