import AVFoundation
import AVKit
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

private final class TrackingResourceAccessor: SecurityScopedResourceAccessor, Sendable {
    func startAccessing(_ url: URL) -> Bool { true }
    func stopAccessing(_ url: URL) {}
}

private final class AsyncGate: @unchecked Sendable {
    private let lock = NSLock()
    private var entered = false
    private var released = false
    private var continuation: CheckedContinuation<Void, Never>?

    var hasEntered: Bool {
        lock.lock(); defer { lock.unlock() }
        return entered
    }

    func wait() async {
        await withCheckedContinuation { cont in
            lock.lock()
            entered = true
            if released {
                lock.unlock()
                cont.resume()
                return
            }
            continuation = cont
            lock.unlock()
        }
    }

    func release() {
        lock.lock()
        released = true
        let cont = continuation
        continuation = nil
        lock.unlock()
        cont?.resume()
    }
}

private final class StubPersonalClient: PersonalLocalDiscoveryClient {
    var searchResponse: PersonalLocalSearchResponse
    var playbackResponse: PersonalLocalPlaybackResponse
    var searchGate: AsyncGate?
    private(set) var playbackRequests = 0

    init(searchResponse: PersonalLocalSearchResponse, playbackResponse: PersonalLocalPlaybackResponse) {
        self.searchResponse = searchResponse
        self.playbackResponse = playbackResponse
    }

    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
        await searchGate?.wait()
        return searchResponse
    }

    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
        playbackRequests += 1
        return playbackResponse
    }
}

@MainActor
private enum PlaybackRaceFixtures {
    static func makeAuthorizedDiscoveryModel(
        sourceURL: URL,
        child: RaceBarrierBridgeChild,
        loadPlaybackTrackSegments: (@Sendable (URL) async throws -> [PlaybackSegmentMapping])? = nil
    ) -> (model: DiscoveryModel, accessManager: SecurityScopedAccessManager) {
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let model = DiscoveryModel(
            bridge: PythonBridge(controller: child, parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: loadPlaybackTrackSegments,
            accessManager: accessManager
        )
        model.resolvedBookmarkURLs[.sourceDirectory] = sourceURL
        return (model, accessManager)
    }

    static func makeVideoHit(vectorRowID: Int, pts: Int = 2000) -> BridgeVideoHit {
        BridgeVideoHit(
            rank: 1, score: 0.9, representation_kind: "VIDEO_WINDOW",
            generation_id: "g-1", revision_id: "r-1", video_space_id: "vs-1",
            vector_row_id: vectorRowID, expected_ordinal: 0,
            window_fingerprint: String(repeating: "d", count: 64),
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, start_pts: pts, end_pts_exclusive: pts + 2000,
            timebase_num: 1, timebase_den: 1000,
            evidence_class: "MATCHED", binding_eligible: true,
            occurrence_id: "occ-1", source_revision_id: "rev-1",
            occurrence_bindings: nil
        )
    }

    static func makeCandidate(
        pointKey: String, pts: Int = 2000, occurrenceState: String = "VERIFIED", streamState: String = "VERIFIED"
    ) throws -> BridgeCandidate {
        let json = Data("""
        {"rank":1,"score":0.9,"point_key":"\(pointKey)","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["synthetic"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":\(pts),"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"\(occurrenceState)","stream_attribution_state":"\(streamState)","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}
        """.utf8)
        return try JSONDecoder().decode(BridgeCandidate.self, from: json)
    }

    static func makeLibrarySource(occurrenceID: String, revisionID: String = "rev-1") throws -> BridgeSource {
        let json = Data("""
        {"occurrence_id":"\(occurrenceID)","occurrence_identity_state":"VERIFIED","revision_id":"\(revisionID)","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"NOT_OBSERVED","playback_state":"AVAILABLE"}
        """.utf8)
        return try JSONDecoder().decode(BridgeSource.self, from: json)
    }

    static func makePersonalLocalFixture(sourceURL: URL) -> (hit: PersonalLocalSearchHit, client: StubPersonalClient) {
        let queryDigest = SHA256.hash(data: Data("turn".utf8)).map { String(format: "%02x", $0) }.joined()
        let hit = PersonalLocalSearchHit(
            rank: 1, score: 0.91, generation_id: "g-1", revision_id: "r-1",
            row_id: 1, expected_ordinal: 1, window_fingerprint: "w-1",
            occurrence_id: "occ-1", source_revision_id: "rev-1",
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, start_pts: 0, end_pts_exclusive: 1000,
            timebase_num: 1, timebase_den: 1000,
            processor_receipt: ["processor_id": .string("synthetic")],
            policy: ["policy_id": .string("synthetic")],
            evidence_class: "MATCHED", binding_eligible: true
        )
        let client = StubPersonalClient(
            searchResponse: PersonalLocalSearchResponse(
                status: "OK", error_code: nil, query: "turn", query_id: "q-1",
                snapshot_sha256: String(repeating: "b", count: 64),
                query_sha256: queryDigest,
                compatibility_sha256: String(repeating: "c", count: 64),
                hits: [hit]
            ),
            playbackResponse: PersonalLocalPlaybackResponse(
                status: "OK", availability: "AVAILABLE", occurrence_id: "occ-1",
                occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
                source_revision_id: "rev-1",
                source_locator: sourceURL.appendingPathComponent("clip.mov").path,
                playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
            )
        )
        return (hit, client)
    }

    static func waitUntil(_ condition: () -> Bool, timeout: TimeInterval = 3) async {
        let deadline = Date().addingTimeInterval(timeout)
        while !condition() && Date() < deadline {
            try? await Task.sleep(for: .milliseconds(5))
        }
    }
}

@MainActor
final class PlaybackStaleGuardAndTeardownTests: XCTestCase {
    func testLateSeekCannotRetireReboundPlayerOrReplaceNativePTS() async throws {
        let gate = AsyncGate()
        let player = AVPlayer()
        let pts = 9_007_199_254_740_993
        let range = CMTimeRange(start: CMTime(value: Int64(pts) - 1, timescale: 1000),
                                duration: CMTime(value: 5000, timescale: 1000))
        let segment = PlaybackSegmentMapping(isEmpty: false, source: range, target: range)
        let model = DiscoveryModel(
            bridge: PythonBridge(controller: RaceBarrierBridgeChild(), parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }),
            makePlaybackPlayer: { _ in player },
            seekPlaybackPlayer: { _, time in
                XCTAssertEqual(time.value, Int64(pts))
                XCTAssertEqual(time.timescale, 1000)
                await gate.wait()
                return true
            },
            loadPlaybackTrackSegments: { _ in [segment] }
        )
        let hit = PlaybackRaceFixtures.makeVideoHit(vectorRowID: 1, pts: pts)
        model.selectedVideoHit = hit
        model.playVideoHitOriginalSource(hit)
        await PlaybackRaceFixtures.waitUntil { gate.hasEntered }
        defer { gate.release() }
        XCTAssertTrue(gate.hasEntered, model.previewStatus)
        let seek = try XCTUnwrap(model.activePlaybackSeekTask)

        let newer = model.beginPlaybackRequest(for: .candidate("video-hit:\(hit.id)"))
        model.bindPlayerForTesting(player, to: newer.owner)
        model.previewStatus = "Replacement playback active."
        gate.release()
        _ = await seek.value
        await Task.yield()
        XCTAssertTrue(model.isCurrentPlaybackRequest(newer))
        XCTAssertTrue(model.player === player)
        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.previewStatus, "Replacement playback active.")
    }

    func testVideoPlaybackStaleReturnDoesNotClobberStateAndReleasesUnusedLease() async {
        let sourceURL = URL(fileURLWithPath: "/synthetic/video-root")
        let child = RaceBarrierBridgeChild(playbackLocator: sourceURL.appendingPathComponent("clip.mov").path)
        let segmentGate = AsyncGate()
        let validSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
        )
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: sourceURL, child: child,
            loadPlaybackTrackSegments: { _ in await segmentGate.wait(); return [validSegment] }
        )

        let hit1 = PlaybackRaceFixtures.makeVideoHit(vectorRowID: 1)
        let hit2 = PlaybackRaceFixtures.makeVideoHit(vectorRowID: 2)
        model.selectedVideoHit = hit1
        model.playVideoHitOriginalSource(hit1)

        await PlaybackRaceFixtures.waitUntil { segmentGate.hasEntered }
        XCTAssertTrue(segmentGate.hasEntered, model.previewStatus)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        let newerPlayer = AVPlayer()
        model.selectedVideoHit = hit2
        let newer = model.beginPlaybackRequest(for: .candidate("video-hit:\(hit2.id)"))
        model.bindPlayerForTesting(newerPlayer, to: newer.owner)
        model.previewStatus = "Newer video playback active."

        segmentGate.release()
        await PlaybackRaceFixtures.waitUntil { accessManager.activeCount(for: sourceURL) == 1 }

        XCTAssertTrue(model.isCurrentPlaybackRequest(newer))
        XCTAssertTrue(model.player === newerPlayer, "Stale video playback return must not clear active player.")
        XCTAssertEqual(model.previewStatus, "Newer video playback active.", "Stale return must not call setPlaybackFailure.")
        XCTAssertTrue(model.isWorking, "Stale return must not clear isWorking for a newer request.")
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1, "Unused playback lease must be released on stale return.")
    }

    func testCandidatePlaybackStaleReturnDoesNotClobberStateAndReleasesUnusedLease() async throws {
        let sourceURL = URL(fileURLWithPath: "/synthetic/candidate-root")
        let child = RaceBarrierBridgeChild(playbackLocator: sourceURL.appendingPathComponent("cand.mov").path)
        let segmentGate = AsyncGate()
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: sourceURL, child: child,
            loadPlaybackTrackSegments: { _ in await segmentGate.wait(); return [] }
        )

        let cand1 = try PlaybackRaceFixtures.makeCandidate(pointKey: "pk-1")
        let cand2 = try PlaybackRaceFixtures.makeCandidate(pointKey: "pk-2")
        model.selectedCandidate = cand1
        model.playPreview()

        await PlaybackRaceFixtures.waitUntil { segmentGate.hasEntered }
        XCTAssertTrue(segmentGate.hasEntered, model.previewStatus)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        let newerPlayer = AVPlayer()
        model.selectedCandidate = cand2
        let newer = model.beginPlaybackRequest(for: .candidate(cand2.playbackOwnerID))
        model.bindPlayerForTesting(newerPlayer, to: newer.owner)
        model.previewStatus = "Newer candidate preview active."

        segmentGate.release()
        await PlaybackRaceFixtures.waitUntil { accessManager.activeCount(for: sourceURL) == 1 }

        XCTAssertTrue(model.isCurrentPlaybackRequest(newer))
        XCTAssertTrue(model.player === newerPlayer, "Stale candidate failure must not clear active player.")
        XCTAssertEqual(model.previewStatus, "Newer candidate preview active.", "Stale unmapped failure must not call setPlaybackFailure.")
        XCTAssertTrue(model.isWorking, "Stale candidate task must not clear isWorking for a newer request.")
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1, "Unused playback lease must be released when stale previewTarget fails.")
    }

    func testReusedPointKeyDoesNotSeekStaleNativeTiming() async throws {
        try await checkStaleCandidate(replacement: PlaybackRaceFixtures.makeCandidate(pointKey: "same", pts: 2001))
    }

    func testReusedPointKeyDoesNotSeekAfterIdentityOrStreamDowngrade() async throws {
        try await checkStaleCandidate(replacement: PlaybackRaceFixtures.makeCandidate(pointKey: "same", occurrenceState: "UNVERIFIED"))
        try await checkStaleCandidate(replacement: PlaybackRaceFixtures.makeCandidate(pointKey: "same", streamState: "UNVERIFIED"))
    }

    private func checkStaleCandidate(replacement: BridgeCandidate) async throws {
        let root = URL(fileURLWithPath: "/synthetic/candidate-root")
        let child = RaceBarrierBridgeChild(playbackLocator: root.appendingPathComponent("clip.mov").path)
        let gate = AsyncGate()
        let range = CMTimeRange(start: .zero, duration: CMTime(value: 4, timescale: 1))
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: root, child: child,
            loadPlaybackTrackSegments: { _ in
                await gate.wait()
                return [PlaybackSegmentMapping(isEmpty: false, source: range, target: range)]
            }
        )
        model.selectedCandidate = try PlaybackRaceFixtures.makeCandidate(pointKey: "same", pts: 2000)
        model.playPreview()
        await PlaybackRaceFixtures.waitUntil { gate.hasEntered }
        defer { gate.release() }
        XCTAssertTrue(gate.hasEntered, model.previewStatus)
        XCTAssertEqual(accessManager.activeCount(for: root), 2)
        model.selectedCandidate = replacement
        model.previewStatus = "Selection changed."
        gate.release()
        await PlaybackRaceFixtures.waitUntil { !model.isWorking }
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: root), 1)
        XCTAssertEqual(model.previewStatus, "Selection changed.")
    }

    func testClearedSourcePlaybackDoesNotClobberReplacementPlayer() async throws {
        let child = RaceBarrierBridgeChild()
        child.blockNextResponse("source_identity_playback")

        let model = DiscoveryModel(
            bridge: PythonBridge(controller: child, parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }),
            makePlaybackPlayer: { _ in AVPlayer() }
        )
        let source1 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-1")
        let source2 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-2")

        model.playLibrarySource(source1)
        let entered = await Task.detached { child.waitForResponse() }.value
        XCTAssertTrue(entered)
        XCTAssertTrue(model.isWorking)

        let newerPlayer = AVPlayer()
        let newer = model.beginPlaybackRequest(for: .library(source2.presentationIdentity))
        model.bindPlayerForTesting(newerPlayer, to: newer.owner)
        model.previewStatus = "Newer source playback active."

        child.releaseResponse()
        try? await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.isCurrentPlaybackRequest(newer))
        XCTAssertTrue(model.player === newerPlayer)
        XCTAssertEqual(model.previewStatus, "Newer source playback active.")
        XCTAssertTrue(model.isWorking, "Stale source playback must not reset isWorking for newer request.")
    }

    func testSelectLibrarySourceClearsActivePlayerAndReleasesPlaybackLease() async throws {
        let sourceURL = URL(fileURLWithPath: "/synthetic/library-root")
        let child = RaceBarrierBridgeChild(playbackLocator: sourceURL.appendingPathComponent("library-clip.mov").path)
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: sourceURL, child: child
        )

        let source1 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-1")
        let source2 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-2")

        model.playLibrarySource(source1)
        await PlaybackRaceFixtures.waitUntil { !model.isWorking }
        XCTAssertNotNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        model.selectLibrarySource(source2)

        XCTAssertNil(model.player, "Switching library sources must clear the active AVPlayer.")
        XCTAssertNil(model.playerPresentationOwner)
        XCTAssertEqual(model.selectedSource?.presentationIdentity, source2.presentationIdentity)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1, "Switching library sources must release the playback lease.")
    }

    func testInvalidPersonalSearchClearsDisplayedHitPlaybackAndLease() async {
        let root = URL(fileURLWithPath: "/synthetic/personal-root")
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: root, child: RaceBarrierBridgeChild()
        )
        model.personalLocalLibrarySearchStartupConfiguration = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7", weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-digest"
        )
        model.discoverSearchMode = .personalLocal
        let (hit, client) = PlaybackRaceFixtures.makePersonalLocalFixture(sourceURL: root)
        for (query, topK) in [(" \n", 10), ("turn", 0), ("turn", 101)] {
            model.personalLocalQuery = "turn"
            model.personalLocalTopK = 10
            await model.searchPersonalLocal(using: client)
            model.selectPersonalLocalHit(hit)
            await model.playPersonalLocalSource(for: hit, using: client)
            XCTAssertNotNil(model.player)
            XCTAssertEqual(accessManager.activeCount(for: root), 1)

            model.personalLocalQuery = query
            model.personalLocalTopK = topK
            await model.searchPersonalLocal(using: client)
            XCTAssertTrue(model.personalLocalHits.isEmpty)
            XCTAssertNil(model.selectedPersonalLocalHit)
            XCTAssertNil(model.player)
            XCTAssertNil(model.playerPresentationOwner)
            XCTAssertEqual(accessManager.activeCount(for: root), 0)
        }
    }

    func testStandalonePersonalPlaybackCannotStartDuringSearch() async {
        let root = URL(fileURLWithPath: "/synthetic/personal-root")
        let (hit, client) = PlaybackRaceFixtures.makePersonalLocalFixture(sourceURL: root)
        let model = PersonalLocalDiscoveryModel()
        model.query = "turn"
        await model.search(using: client)
        XCTAssertEqual(model.hits, [hit])
        let gate = AsyncGate()
        client.searchGate = gate
        let pending = Task { await model.search(using: client) }
        await PlaybackRaceFixtures.waitUntil { gate.hasEntered }
        XCTAssertTrue(model.isWorking)
        await model.playOriginalSource(for: hit, using: client)
        gate.release()
        await pending.value
        XCTAssertEqual(client.playbackRequests, 0)
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
    }

    func testPersonalLocalSearchReleasesPlayback() async {
        let sourceURL = URL(fileURLWithPath: "/synthetic/personal-root")
        let accessManager = SecurityScopedAccessManager(accessor: TrackingResourceAccessor())
        let model = PersonalLocalDiscoveryModel(
            accessManager: accessManager, authorizedURLsProvider: { [sourceURL] }
        )
        let (eligibleHit, client) = PlaybackRaceFixtures.makePersonalLocalFixture(sourceURL: sourceURL)

        await model.playOriginalSource(for: eligibleHit, using: client)
        XCTAssertNotNil(model.player)
        XCTAssertNotNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1)

        model.stopPlayback()
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        await model.playOriginalSource(for: eligibleHit, using: client)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1)

        model.query = "turn"
        await model.search(using: client)
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
    }
}
