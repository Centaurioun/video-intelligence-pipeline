import XCTest
import CryptoKit
import AVKit
@testable import VIPDesktop

@MainActor
final class PersonalLocalDiscoveryTests: XCTestCase {
    private final class StubClient: PersonalLocalDiscoveryClient {
        var response: PersonalLocalSearchResponse
        var calls: [(String, Int)] = []
        var playbackResponse = PersonalLocalPlaybackResponse(
            status: "UNAVAILABLE", availability: "UNAVAILABLE", occurrence_id: nil,
            occurrence_identity_state: nil, custody_state: nil, source_revision_id: nil, source_locator: nil,
            playback_identity_continuity: "NOT_ESTABLISHED", error_code: "SOURCE_PLAYBACK_UNAVAILABLE"
        )
        var playbackCalls: [String] = []

        init(response: PersonalLocalSearchResponse) { self.response = response }

        func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
            calls.append((query, topK))
            return response
        }

        func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
            playbackCalls.append("\(occurrenceID):\(sourceRevisionID)")
            return playbackResponse
        }
    }

    private final class SuspendedClient: PersonalLocalDiscoveryClient {
        private(set) var calls: [(String, Int)] = []
        private(set) var continuation: CheckedContinuation<Bool, Never>?
        var response: PersonalLocalSearchResponse?
        let started: XCTestExpectation

        init(started: XCTestExpectation) { self.started = started }

        func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
            calls.append((query, topK))
            let succeeded = await withCheckedContinuation { continuation in
                self.continuation = continuation
                started.fulfill()
            }
            guard succeeded, let response else { throw BridgeError.invalidPayload }
            return response
        }

        func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
            XCTFail("Unexpected playback request")
            throw BridgeError.invalidPayload
        }

        func complete(with response: PersonalLocalSearchResponse) {
            self.response = response
            let pending = continuation
            continuation = nil
            pending?.resume(returning: true)
        }

        func fail() {
            let pending = continuation
            continuation = nil
            pending?.resume(returning: false)
        }
    }

    private func response(status: String, error: String? = nil, query: String? = nil,
                          hits: [PersonalLocalSearchHit] = []) -> PersonalLocalSearchResponse {
        let digest = query.map { SHA256.hash(data: Data($0.utf8)).map { String(format: "%02x", $0) }.joined() }
        return PersonalLocalSearchResponse(status: status, error_code: error, query: query,
            query_id: "query-id", snapshot_sha256: String(repeating: "b", count: 64),
            query_sha256: digest, compatibility_sha256: String(repeating: "c", count: 64), hits: hits)
    }

    private func hit(
        bindingEligible: Bool = false,
        occurrenceID: String = "occurrence-1", sourceRevisionID: String = "source-revision-1"
    ) -> PersonalLocalSearchHit {
        PersonalLocalSearchHit(
            rank: 1, score: 0.91, generation_id: "generation-1", revision_id: "revision-1",
            row_id: 2, expected_ordinal: 2,
            window_fingerprint: "window-2", occurrence_id: occurrenceID,
            source_revision_id: sourceRevisionID, source_sha256: String(repeating: "a", count: 64),
            stream_index: 3, start_pts: 9001, end_pts_exclusive: 18001,
            timebase_num: 1001, timebase_den: 30000,
            processor_receipt: ["processor_id": .string("synthetic-processor")],
            policy: ["sampling_policy_id": .string("fixture-policy")],
            evidence_class: "MATCHED", binding_eligible: bindingEligible
        )
    }

    private func configuredDiscoveryModel() -> DiscoveryModel {
        DiscoveryModel(launcherArguments: [
            "--personal-local-library-search-authorization-record", "/trusted/authorization.json",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-1",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest-1",
        ])
    }

    func testDiscoverOwnerPresentsPersonalLocalResultsInItsSearchMode() async {
        let result = hit()
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [result]))
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        model.personalLocalTopK = 7

        await model.searchPersonalLocal(using: client)

        XCTAssertEqual(model.section, .search)
        XCTAssertEqual(model.discoverSearchMode, .personalLocal)
        XCTAssertEqual(model.personalLocalHits, [result])
        XCTAssertEqual(model.personalLocalStatus, "Found 1 source-attributed result(s).")
        XCTAssertEqual(model.personalLocalHits.first?.start_pts, result.start_pts)
        XCTAssertEqual(model.personalLocalHits.first?.end_pts_exclusive, result.end_pts_exclusive)
        XCTAssertEqual(model.personalLocalHits.first?.source_revision_id, result.source_revision_id)
        XCTAssertEqual(model.personalLocalHits.first?.evidence_class, result.evidence_class)
        XCTAssertEqual(model.personalLocalAcceptance?.query, "turn")
        XCTAssertEqual(model.personalLocalAcceptance?.queryID, "query-id")
        XCTAssertEqual(model.personalLocalAcceptance?.snapshotSHA256, String(repeating: "b", count: 64))
        XCTAssertEqual(model.personalLocalAcceptance?.compatibilitySHA256, String(repeating: "c", count: 64))
        XCTAssertEqual(model.personalLocalAcceptance?.querySHA256, querySHA256ForTests("turn"))
        XCTAssertEqual(client.calls.map { $0.0 }, ["turn"])
        XCTAssertEqual(client.calls.map { $0.1 }, [7])
        XCTAssertFalse(model.isWorking)
    }

    func testDiscoverOwnerRejectsPersonalLocalCompletionAfterStartupContextChange() async {
        let result = hit()
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [result]))
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        await model.searchPersonalLocal(using: client)
        XCTAssertEqual(model.personalLocalHits, [result])

        model.handleStartupSettingsChange()

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertEqual(model.personalLocalStatus, "Personal Local session is not connected.")
    }

    func testDiscoverOwnerRejectsInFlightCompletionAfterStartupContextChange() async {
        let started = expectation(description: "search entered client")
        let client = SuspendedClient(started: started)
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        let search = Task { await model.searchPersonalLocal(using: client) }
        await fulfillment(of: [started], timeout: 2)

        model.handleStartupSettingsChange()
        client.complete(with: response(status: "OK", query: "turn", hits: [hit()]))
        await search.value

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertEqual(model.personalLocalStatus, "Personal Local session is not connected.")
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.selectedPersonalLocalHit)
    }

    func testDiscoverOwnerRejectsAtoBtoACompletionAndKeepsAdmissionDrained() async {
        let started = expectation(description: "first search entered client")
        let client = SuspendedClient(started: started)
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        let search = Task { await model.searchPersonalLocal(using: client) }
        await fulfillment(of: [started], timeout: 2)

        model.discoverSearchMode = .workspace
        model.discoverSearchMode = .personalLocal
        let duplicate = StubClient(response: response(status: "OK", query: "turn", hits: [hit()]))
        await model.searchPersonalLocal(using: duplicate)
        XCTAssertTrue(duplicate.calls.isEmpty, "A second bridge operation cannot start before the first drains.")

        client.complete(with: response(status: "OK", query: "turn", hits: [hit()]))
        await search.value

        XCTAssertTrue(model.personalLocalHits.isEmpty, "A → B → A must not revive the old Discover identity.")
        XCTAssertEqual(model.personalLocalStatus, "Personal Local session is not connected.")
        XCTAssertFalse(model.isWorking)
        await model.searchPersonalLocal(using: duplicate)
        XCTAssertEqual(duplicate.calls.count, 1, "Admission reopens only after the old operation completes.")
    }

    func testDiscoverOwnerIgnoresStaleFailureAfterContextChange() async {
        let started = expectation(description: "search entered client")
        let client = SuspendedClient(started: started)
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        let search = Task { await model.searchPersonalLocal(using: client) }
        await fulfillment(of: [started], timeout: 2)

        model.handleStartupSettingsChange()
        client.fail()
        await search.value

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertEqual(model.personalLocalStatus, "Personal Local session is not connected.")
        XCTAssertFalse(model.isWorking)
    }

    func testDiscoverOwnerRejectsDisabledOrPartialCapabilityWithoutCallingClient() async {
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [hit()]))
        let disabled = DiscoveryModel()
        disabled.discoverSearchMode = .personalLocal
        disabled.personalLocalQuery = "turn"
        await disabled.searchPersonalLocal(using: client)
        XCTAssertEqual(disabled.personalLocalStatus, "Personal Local capability is unavailable.")

        let partial = DiscoveryModel(launcherArguments: [
            "--personal-local-library-search-authorization-record", "/trusted/authorization.json",
        ])
        partial.discoverSearchMode = .personalLocal
        partial.personalLocalQuery = "turn"
        await partial.searchPersonalLocal(using: client)
        XCTAssertEqual(partial.personalLocalStatus, "Personal Local capability is unavailable.")
        XCTAssertTrue(client.calls.isEmpty)
        XCTAssertTrue(partial.personalLocalHits.isEmpty)
    }

    func testDiscoverOwnerRequiresReturnedQueryAndPreservesBackendIdentity() async {
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        let mismatched = StubClient(response: response(status: "OK", query: "different query", hits: [hit()]))

        await model.searchPersonalLocal(using: mismatched)

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertEqual(model.personalLocalStatus, "Personal Local response did not match the submitted query or snapshot.")
    }

    func testDiscoverOwnerRoutesOriginalPlaybackWithExactOccurrenceAndRevision() async {
        let result = hit(bindingEligible: true, occurrenceID: "occurrence-exact", sourceRevisionID: "revision-exact")
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [result]))
        client.playbackResponse = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occurrence-exact",
            occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
            source_revision_id: "revision-exact", source_locator: "/synthetic/not-opened.mov",
            playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
        )
        let sharedPlayer = AVPlayer()
        let model = DiscoveryModel(
            launcherArguments: [
                "--personal-local-library-search-authorization-record", "/trusted/authorization.json",
                "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
                "--personal-local-library-model-root", "/trusted/model",
                "--personal-local-library-model-revision", "revision-1",
                "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
                "--personal-local-library-processor-digest", "processor-digest-1",
            ],
            makePlaybackPlayer: { _ in sharedPlayer }
        )
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        await model.searchPersonalLocal(using: client)
        model.selectPersonalLocalHit(result)

        await model.playPersonalLocalSource(for: result, using: client)

        XCTAssertEqual(client.playbackCalls, ["occurrence-exact:revision-exact"])
        XCTAssertTrue(model.player === sharedPlayer)
        XCTAssertTrue(model.ownsPlayer(for: .candidate("personal-local:\(result.id)")))
        XCTAssertEqual(model.previewStatus, "Original-source playback is inspection-only; source PTS remains the exact locator.")
    }

    func testDiscoverOwnerNeverRequestsPlaybackForIneligibleOrAmbiguousHit() async {
        let ineligible = hit(bindingEligible: false, occurrenceID: "occurrence", sourceRevisionID: "revision")
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [ineligible]))
        let model = configuredDiscoveryModel()
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"
        await model.searchPersonalLocal(using: client)
        model.selectPersonalLocalHit(ineligible)
        XCTAssertEqual(model.selectedPersonalLocalHit, ineligible, "Ineligible hits remain inspectable as evidence.")
        await model.playPersonalLocalSource(for: ineligible, using: client)

        XCTAssertTrue(client.playbackCalls.isEmpty)
        XCTAssertNil(model.player)

        let ambiguous = hit(bindingEligible: true, occurrenceID: "", sourceRevisionID: "revision")
        let ambiguousClient = StubClient(response: response(status: "OK", query: "turn", hits: [ambiguous]))
        let secondModel = configuredDiscoveryModel()
        secondModel.discoverSearchMode = .personalLocal
        secondModel.personalLocalQuery = "turn"
        await secondModel.searchPersonalLocal(using: ambiguousClient)
        secondModel.selectPersonalLocalHit(ambiguous)
        await secondModel.playPersonalLocalSource(for: ambiguous, using: ambiguousClient)

        XCTAssertTrue(ambiguousClient.playbackCalls.isEmpty)
        XCTAssertNil(secondModel.player)
    }

    func testDiscoverModeRoundTripDoesNotReviveWorkspaceSelectionOrPlaybackAuthority() async {
        let model = configuredDiscoveryModel()
        let workspaceCandidate = try! JSONDecoder().decode(BridgeCandidate.self, from: Data(
            #"{"candidate_ref":"workspace-candidate","source_revision_id":"workspace-revision","binding_eligible":true}"#.utf8
        ))
        let workspacePlayer = AVPlayer()
        model.candidates = [workspaceCandidate]
        model.selectedCandidate = workspaceCandidate
        model.player = workspacePlayer

        model.discoverSearchMode = .personalLocal
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertNil(model.selectedCandidate)
        XCTAssertNil(model.player)

        let localHit = hit(bindingEligible: true)
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [localHit]))
        model.personalLocalQuery = "turn"
        await model.searchPersonalLocal(using: client)
        model.selectPersonalLocalHit(localHit)

        model.discoverSearchMode = .workspace

        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertNil(model.selectedCandidate)
        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.selectedPersonalLocalHit)
        XCTAssertNil(model.player)
    }

    func testDiscoverOwnerRejectsSamePresentationIDWithDifferentRevisionOrEligibility() async {
        for (spoofedRevision, spoofedEligibility) in [("source-revision-1", false), ("source-revision-other", true)] {
            let accepted = hit(bindingEligible: true)
            let client = StubClient(response: response(status: "OK", query: "turn", hits: [accepted]))
            let model = configuredDiscoveryModel()
            model.discoverSearchMode = .personalLocal
            model.personalLocalQuery = "turn"
            await model.searchPersonalLocal(using: client)
            model.selectPersonalLocalHit(accepted)

            let spoofed = hit(bindingEligible: spoofedEligibility, sourceRevisionID: spoofedRevision)
            XCTAssertEqual(spoofed.id, accepted.id, "This regression must exercise a same-presentation-ID value.")
            model.selectPersonalLocalHit(spoofed)
            await model.playPersonalLocalSource(for: spoofed, using: client)

            XCTAssertEqual(model.selectedPersonalLocalHit, accepted)
            XCTAssertTrue(client.playbackCalls.isEmpty)
            XCTAssertNil(model.player)
        }
    }

    private func querySHA256ForTests(_ query: String) -> String {
        SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    func testPersistentModelKeepsQueryAndDisplaysNativeSourceTiming() async {
        let result = hit()
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [result]))
        let model = PersonalLocalDiscoveryModel()
        model.query = "turn"
        model.topK = 7

        await model.search(using: client)

        XCTAssertEqual(model.query, "turn")
        XCTAssertEqual(model.hits, [result])
        XCTAssertEqual(model.hits.first?.timingSummary, "PTS 9001..<18001 · 1001/30000 s · stream 3")
        XCTAssertEqual(model.status, "Found 1 source-attributed result(s).")
        XCTAssertEqual(client.calls.map { $0.0 }, ["turn"])
        XCTAssertEqual(client.calls.map { $0.1 }, [7])
    }

    func testUnavailableAndNoMatchStatesArePreserved() async {
        let model = PersonalLocalDiscoveryModel()
        model.query = "query"
        let unavailable = StubClient(response: response(status: "UNAVAILABLE", error: "PERSONAL_LOCAL_SESSION_UNAVAILABLE"))
        await model.search(using: unavailable)
        XCTAssertEqual(model.status, "PERSONAL_LOCAL_SESSION_UNAVAILABLE")

        let noMatch = StubClient(response: response(status: "NO_MATCH", query: "query"))
        await model.search(using: noMatch)
        XCTAssertEqual(model.status, "No matching moments were found.")
    }

    func testFailedOrUnexpectedSearchNeverDisplaysStaleOrUntrustedHits() async {
        let model = PersonalLocalDiscoveryModel()
        let previousHit = hit(occurrenceID: "previous-occurrence")
        model.query = "first query"
        await model.search(using: StubClient(response: response(status: "OK", query: "first query", hits: [previousHit])))
        XCTAssertEqual(model.hits, [previousHit])

        let noMatchResponseHit = hit(occurrenceID: "no-match-response-occurrence")
        model.query = "no-match query"
        await model.search(using: StubClient(response: response(
            status: "NO_MATCH", query: "no-match query", hits: [noMatchResponseHit]
        )))
        XCTAssertTrue(model.hits.isEmpty)
        XCTAssertEqual(model.status, "No matching moments were found.")

        model.query = "second successful query"
        await model.search(using: StubClient(response: response(
            status: "OK", query: "second successful query", hits: [previousHit]
        )))
        XCTAssertEqual(model.hits, [previousHit])

        let unavailableResponseHit = hit(occurrenceID: "unavailable-response-occurrence")
        model.query = "unavailable query"
        await model.search(using: StubClient(response: response(
            status: "UNAVAILABLE", error: "SESSION_UNAVAILABLE",
            query: "unavailable query", hits: [unavailableResponseHit]
        )))
        XCTAssertTrue(model.hits.isEmpty)
        XCTAssertEqual(model.status, "SESSION_UNAVAILABLE")

        let failedResponseHit = hit(occurrenceID: "failed-response-occurrence")
        model.query = "third successful query"
        await model.search(using: StubClient(response: response(
            status: "OK", query: "third successful query", hits: [previousHit]
        )))
        XCTAssertEqual(model.hits, [previousHit])

        model.query = "failed query"
        await model.search(using: StubClient(response: response(
            status: "ERROR", error: "SEARCH_FAILED", query: "failed query", hits: [failedResponseHit]
        )))
        XCTAssertTrue(model.hits.isEmpty)
        XCTAssertEqual(model.status, "SEARCH_FAILED")

        let unexpectedResponseHit = hit(occurrenceID: "unexpected-response-occurrence")
        model.query = "fourth successful query"
        await model.search(using: StubClient(response: response(
            status: "OK", query: "fourth successful query", hits: [previousHit]
        )))
        XCTAssertEqual(model.hits, [previousHit])

        model.query = "unexpected query"
        await model.search(using: StubClient(response: response(
            status: "UNRECOGNIZED", query: "unexpected query", hits: [unexpectedResponseHit]
        )))
        XCTAssertTrue(model.hits.isEmpty)
        XCTAssertEqual(model.status, "Unexpected Personal Local response: UNRECOGNIZED.")
    }

    func testMatchedResultUsesOnlyOriginalIdentityResolverForPlayback() async {
        let eligibleHit = hit(bindingEligible: true)
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [eligibleHit]))
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: eligibleHit, using: client)

        XCTAssertEqual(client.playbackCalls, ["occurrence-1:source-revision-1"])
        XCTAssertEqual(model.playbackStatus, "SOURCE_PLAYBACK_UNAVAILABLE")
        XCTAssertNil(model.player)
    }

    func testSearchRejectsResultBoundToDifferentSubmittedQuery() async {
        let client = StubClient(response: response(status: "OK", query: "another query", hits: [hit()]))
        let model = PersonalLocalDiscoveryModel()
        model.query = "submitted query"

        await model.search(using: client)

        XCTAssertTrue(model.hits.isEmpty)
        XCTAssertEqual(model.status, "Personal Local response did not match the submitted query or snapshot.")
        XCTAssertEqual(client.calls.map { $0.0 }, ["submitted query"])
    }

    func testEligiblePlaybackUsesExistingOccurrenceIdentityMappingAndPreservesUnavailableState() async {
        let eligibleHit = hit(bindingEligible: true)
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [eligibleHit]))
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: eligibleHit, using: client)

        XCTAssertEqual(client.playbackCalls, ["occurrence-1:source-revision-1"])
        XCTAssertEqual(model.playbackStatus, "SOURCE_PLAYBACK_UNAVAILABLE")
        XCTAssertNil(model.player)
    }

    func testSyntheticVerifiedMappingThroughPlayMethodInstallsAvailablePlayer() async {
        // This synthetic eligible hit exercises the successful UI branch only; it does not promote search evidence.
        let syntheticEligibleHit = hit(bindingEligible: true)
        let client = StubClient(response: response(status: "OK", query: "synthetic turn", hits: [syntheticEligibleHit]))
        client.playbackResponse = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occurrence-1",
            occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
            source_revision_id: "source-revision-1", source_locator: "/tmp/synthetic-source.mp4",
            playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
        )
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: syntheticEligibleHit, using: client)

        XCTAssertEqual(client.playbackCalls, ["occurrence-1:source-revision-1"])
        XCTAssertNotNil(model.player)
        XCTAssertNotNil(model.player?.currentItem)
        XCTAssertTrue(model.playbackStatus.hasPrefix("Original source playback requested from the beginning"))
        XCTAssertTrue(model.playbackStatus.contains("continuity is NOT_ESTABLISHED"))
    }

    func testAmbiguousOccurrenceIdentityNeverReachesPlaybackResolver() async {
        let ambiguousHit = hit(bindingEligible: true, occurrenceID: "", sourceRevisionID: "")
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [ambiguousHit]))
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: ambiguousHit, using: client)

        XCTAssertTrue(client.playbackCalls.isEmpty)
        XCTAssertEqual(model.playbackStatus, "Original playback is unavailable because source identity is ambiguous.")
    }

    func testPlaybackConsumesOnlyMatchingVerifiedPreservedResolverMapping() {
        let valid = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occurrence-1",
            occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
            source_revision_id: "source-revision-1",
            source_locator: "/tmp/synthetic-source.mp4", playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: nil
        )
        XCTAssertEqual(
            PersonalLocalDiscoveryModel.validatedPlaybackURL(
                from: valid, for: "occurrence-1", expectedSourceRevisionID: "source-revision-1"
            )?.path,
            "/tmp/synthetic-source.mp4"
        )
        XCTAssertNil(PersonalLocalDiscoveryModel.validatedPlaybackURL(
            from: valid, for: "other-occurrence", expectedSourceRevisionID: "source-revision-1"
        ))
        XCTAssertNil(PersonalLocalDiscoveryModel.validatedPlaybackURL(
            from: valid, for: "occurrence-1", expectedSourceRevisionID: "different-revision"
        ))

        let malformed = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occurrence-1",
            occurrence_identity_state: "UNVERIFIED", custody_state: "PRESERVED",
            source_revision_id: "source-revision-1",
            source_locator: "/tmp/synthetic-source.mp4", playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: nil
        )
        XCTAssertNil(PersonalLocalDiscoveryModel.validatedPlaybackURL(
            from: malformed, for: "occurrence-1", expectedSourceRevisionID: "source-revision-1"
        ))

        let relative = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occurrence-1",
            occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
            source_revision_id: "source-revision-1",
            source_locator: "relative/source.mp4", playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: nil
        )
        XCTAssertNil(PersonalLocalDiscoveryModel.validatedPlaybackURL(
            from: relative, for: "occurrence-1", expectedSourceRevisionID: "source-revision-1"
        ))

        let absent = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: nil,
            occurrence_identity_state: nil, custody_state: nil, source_revision_id: nil,
            source_locator: "/tmp/synthetic-source.mp4", playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: nil
        )
        XCTAssertNil(PersonalLocalDiscoveryModel.validatedPlaybackURL(
            from: absent, for: "occurrence-1", expectedSourceRevisionID: "source-revision-1"
        ))
    }

    func testSearchHitDecodesOccurrenceToSourceRevisionMapping() throws {
        let data = #"{"rank":1,"score":0.9,"generation_id":"generation-1","revision_id":"index-revision-1","row_id":0,"expected_ordinal":0,"window_fingerprint":"window-0","occurrence_id":"occurrence-1","source_revision_id":"source-revision-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"start_pts":9001,"end_pts_exclusive":18001,"timebase_num":1001,"timebase_den":30000,"processor_receipt":{"processor_id":"fixture","attempt":1},"policy":{"sampling_policy_id":"policy-v1","enabled":true},"evidence_class":"MATCHED","binding_eligible":false}"#.data(using: .utf8)!

        let decoded = try JSONDecoder().decode(PersonalLocalSearchHit.self, from: data)

        XCTAssertEqual(decoded.uniqueOccurrenceBinding?.occurrence_id, "occurrence-1")
        XCTAssertEqual(decoded.uniqueOccurrenceBinding?.source_revision_id, "source-revision-1")
        XCTAssertEqual(decoded.processor_receipt["attempt"], .integer(1))
        XCTAssertEqual(decoded.policy["enabled"], .boolean(true))
    }

    func testPlayOriginalSourceEnforcesBindingEligibleAndRejectsStaleToken() async {
        let model = PersonalLocalDiscoveryModel()
        let ineligible = hit(bindingEligible: false, occurrenceID: "occ-ineligible", sourceRevisionID: "rev-1")
        let client = StubClient(response: response(status: "OK", query: "turn", hits: [ineligible]))
        client.playbackResponse = PersonalLocalPlaybackResponse(
            status: "OK", availability: "AVAILABLE", occurrence_id: "occ-ineligible",
            occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
            source_revision_id: "rev-1", source_locator: "/tmp/synthetic-source.mp4",
            playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
        )

        await model.playOriginalSource(for: ineligible, using: client)
        XCTAssertTrue(client.playbackCalls.isEmpty)
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)

        // Verify stale playback token is rejected after invalidation
        let owner = PlaybackPresentationOwner.candidate("personal-local:occ-1:rev-1")
        let token = model.playbackController.beginPlayback(owner: owner)
        XCTAssertTrue(model.playbackController.isCurrent(token: token, owner: owner))
        model.playbackController.invalidate()
        XCTAssertFalse(model.playbackController.isCurrent(token: token, owner: owner))
    }
}
