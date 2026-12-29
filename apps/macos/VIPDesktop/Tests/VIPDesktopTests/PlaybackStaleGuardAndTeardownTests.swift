import AVFoundation
import AVKit
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

private final class TrackingResourceAccessor: SecurityScopedResourceAccessor, @unchecked Sendable {
    private let lock = NSLock()
    private(set) var startCalls: [String] = []
    private(set) var stopCalls: [String] = []

    func startAccessing(_ url: URL) -> Bool {
        lock.lock(); defer { lock.unlock() }
        startCalls.append(url.standardizedFileURL.path)
        return true
    }

    func stopAccessing(_ url: URL) {
        lock.lock(); defer { lock.unlock() }
        stopCalls.append(url.standardizedFileURL.path)
    }
}

private final class StaticBookmarkCodec: SecurityScopedBookmarkCodec, @unchecked Sendable {
    func createBookmarkData(for url: URL) throws -> Data {
        Data(url.standardizedFileURL.path.utf8)
    }

    func resolveBookmarkData(_ data: Data) throws -> SecurityScopedResolvedBookmark {
        let path = String(decoding: data, as: UTF8.self)
        return SecurityScopedResolvedBookmark(
            url: URL(fileURLWithPath: path), wasStale: false, refreshedData: nil
        )
    }
}

@MainActor
private final class FixedOpenPanelPresenter: OpenPanelPresenting {
    var nextURL: URL?

    func selectURL(
        title: String, prompt: String, canChooseFiles: Bool,
        canChooseDirectories: Bool, initialDirectory: URL?, showsHiddenFiles: Bool
    ) -> URL? {
        nextURL
    }
}

private final class PlaybackBarrierBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var generation: UUID?
    private var nextFrame = Data()
    private var lastOperation: String?
    private let playbackEntered = DispatchSemaphore(value: 0)
    private let playbackRelease = DispatchSemaphore(value: 0)
    private var blockNextPlayback = false
    private var nextPlaybackLocator: String? = "/synthetic/source.mov"
    private var nextPlaybackOccurrenceID = "occ-1"
    private var nextPlaybackRevisionID = "rev-1"

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return running
    }

    func blockNextPlaybackResponse() {
        lock.lock(); blockNextPlayback = true; lock.unlock()
    }

    func waitForPlayback(timeout: TimeInterval = 2) -> Bool {
        playbackEntered.wait(timeout: .now() + timeout) == .success
    }

    func releasePlayback() { playbackRelease.signal() }

    func configurePlaybackResponse(
        locator: String?, occurrenceID: String = "occ-1", revisionID: String = "rev-1"
    ) {
        lock.lock()
        nextPlaybackLocator = locator
        nextPlaybackOccurrenceID = occurrenceID
        nextPlaybackRevisionID = revisionID
        lock.unlock()
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        running = true
        self.generation = generation
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        guard let object = try JSONSerialization.jsonObject(with: request) as? [String: Any],
              let requestID = object["request_id"] as? String,
              let operation = object["operation"] as? String else {
            throw BridgeError.invalidEnvelope
        }
        lock.lock(); defer { lock.unlock() }
        guard running, self.generation == generation else { throw BridgeError.notRunning }
        lastOperation = operation
        let result = operation == "source_identity_playback" ? playbackResult() : ["status": "OK"]
        let envelope: [String: Any] = [
            "protocol_version": 1, "request_id": requestID, "status": "OK", "result": result,
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope)
        data.append(0x0a)
        nextFrame = data
    }

    private func playbackResult() -> [String: Any] {
        let locatorValue: Any = nextPlaybackLocator ?? NSNull()
        return [
            "status": "OK", "availability": "AVAILABLE",
            "occurrence_id": nextPlaybackOccurrenceID,
            "occurrence_identity_state": "VERIFIED",
            "custody_state": "PRESERVED",
            "source_revision_id": nextPlaybackRevisionID,
            "source_locator": locatorValue,
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "error_code": NSNull(),
        ]
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        guard running, self.generation == generation else {
            lock.unlock()
            throw BridgeError.notRunning
        }
        let frame = nextFrame
        nextFrame = Data()
        let shouldBlockPlayback = lastOperation == "source_identity_playback" && blockNextPlayback
        if shouldBlockPlayback { blockNextPlayback = false }
        lock.unlock()
        if shouldBlockPlayback {
            playbackEntered.signal()
            _ = playbackRelease.wait(timeout: .now() + 5)
        }
        return frame
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); running = false; lock.unlock()
        playbackRelease.signal()
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); running = false; self.generation = nil; lock.unlock()
        return true
    }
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

    init(searchResponse: PersonalLocalSearchResponse, playbackResponse: PersonalLocalPlaybackResponse) {
        self.searchResponse = searchResponse
        self.playbackResponse = playbackResponse
    }

    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
        searchResponse
    }

    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
        playbackResponse
    }
}

@MainActor
private enum PlaybackRaceFixtures {
    static func makeAuthorizedDiscoveryModel(
        sourceURL: URL,
        child: PlaybackBarrierBridgeChild,
        loadPlaybackTrackSegments: (@Sendable (URL) async throws -> [PlaybackSegmentMapping])? = nil
    ) -> (model: DiscoveryModel, accessManager: SecurityScopedAccessManager) {
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: StaticBookmarkCodec())
        let panel = FixedOpenPanelPresenter()
        panel.nextURL = sourceURL
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: loadPlaybackTrackSegments,
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )
        model.chooseSourceDirectory()
        return (model, accessManager)
    }

    static func makeVideoHit(vectorRowID: Int) -> BridgeVideoHit {
        BridgeVideoHit(
            rank: 1, score: 0.9, representation_kind: "VIDEO_WINDOW",
            generation_id: "g-1", revision_id: "r-1", video_space_id: "vs-1",
            vector_row_id: vectorRowID, expected_ordinal: 0,
            window_fingerprint: String(repeating: "d", count: 64),
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, start_pts: 2000, end_pts_exclusive: 4000,
            timebase_num: 1, timebase_den: 1000,
            evidence_class: "MATCHED", binding_eligible: true,
            occurrence_id: "occ-1", source_revision_id: "rev-1",
            occurrence_bindings: nil
        )
    }

    static func makeVerifiedCandidate(pointKey: String) throws -> BridgeCandidate {
        let json = Data("""
        {"rank":1,"score":0.9,"point_key":"\(pointKey)","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["synthetic"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}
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
    func testVideoPlaybackStaleReturnDoesNotClobberStateAndReleasesUnusedLease() async {
        let sourceURL = URL(fileURLWithPath: "/synthetic/video-root")
        let child = PlaybackBarrierBridgeChild()
        child.configurePlaybackResponse(locator: sourceURL.appendingPathComponent("clip.mov").path)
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
        XCTAssertTrue(segmentGate.hasEntered)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        let newerPlayer = AVPlayer()
        let newerRequestID = UUID()
        model.selectedVideoHit = hit2
        model.activeVideoPlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: .candidate("video-hit:\(hit2.id)"))
        model.previewStatus = "Newer video playback active."

        segmentGate.release()
        try? await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === newerPlayer, "Stale video playback return must not clear active player.")
        XCTAssertEqual(model.previewStatus, "Newer video playback active.", "Stale return must not call setPlaybackFailure.")
        XCTAssertTrue(model.isWorking, "Stale return must not clear isWorking for a newer request.")
        XCTAssertEqual(model.activeVideoPlaybackID, newerRequestID)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1, "Unused playback lease must be released on stale return.")
    }

    func testCandidatePlaybackStaleReturnDoesNotClobberStateAndReleasesUnusedLease() async throws {
        let sourceURL = URL(fileURLWithPath: "/synthetic/candidate-root")
        let child = PlaybackBarrierBridgeChild()
        child.configurePlaybackResponse(locator: sourceURL.appendingPathComponent("cand.mov").path)
        let segmentGate = AsyncGate()
        let (model, accessManager) = PlaybackRaceFixtures.makeAuthorizedDiscoveryModel(
            sourceURL: sourceURL, child: child,
            loadPlaybackTrackSegments: { _ in await segmentGate.wait(); return [] }
        )

        let cand1 = try PlaybackRaceFixtures.makeVerifiedCandidate(pointKey: "pk-1")
        let cand2 = try PlaybackRaceFixtures.makeVerifiedCandidate(pointKey: "pk-2")
        model.selectedCandidate = cand1
        model.playPreview()

        await PlaybackRaceFixtures.waitUntil { segmentGate.hasEntered }
        XCTAssertTrue(segmentGate.hasEntered)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        let newerPlayer = AVPlayer()
        let newerRequestID = UUID()
        model.selectedCandidate = cand2
        model.activeCandidatePlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: .candidate(cand2.playbackOwnerID))
        model.previewStatus = "Newer candidate preview active."

        segmentGate.release()
        try? await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === newerPlayer, "Stale candidate failure must not clear active player.")
        XCTAssertEqual(model.previewStatus, "Newer candidate preview active.", "Stale unmapped failure must not call setPlaybackFailure.")
        XCTAssertTrue(model.isWorking, "Stale candidate task must not clear isWorking for a newer request.")
        XCTAssertEqual(model.activeCandidatePlaybackID, newerRequestID)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1, "Unused playback lease must be released when stale previewTarget fails.")
    }

    func testSourcePlaybackStaleReturnChecksSettingsAndRequestIDWithoutClobberingState() async throws {
        let child = PlaybackBarrierBridgeChild()
        child.configurePlaybackResponse(locator: "/synthetic/source-1.mov", occurrenceID: "occ-1", revisionID: "rev-1")
        child.blockNextPlaybackResponse()

        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() }
        )
        let source1 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-1")
        let source2 = try PlaybackRaceFixtures.makeLibrarySource(occurrenceID: "occ-2")

        model.playLibrarySource(source1)
        let entered = await Task.detached { child.waitForPlayback() }.value
        XCTAssertTrue(entered)

        let newerPlayer = AVPlayer()
        let newerRequestID = UUID()
        model.activeSourcePlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: .library(source2.presentationIdentity))
        model.previewStatus = "Newer source playback active."

        child.releasePlayback()
        try? await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === newerPlayer)
        XCTAssertEqual(model.previewStatus, "Newer source playback active.")
        XCTAssertTrue(model.isWorking, "Stale source playback must not reset isWorking for newer request.")
        XCTAssertEqual(model.activeSourcePlaybackID, newerRequestID)
    }

    func testSelectLibrarySourceClearsActivePlayerAndReleasesPlaybackLease() async throws {
        let sourceURL = URL(fileURLWithPath: "/synthetic/library-root")
        let child = PlaybackBarrierBridgeChild()
        child.configurePlaybackResponse(
            locator: sourceURL.appendingPathComponent("library-clip.mov").path,
            occurrenceID: "occ-1", revisionID: "rev-1"
        )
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

    func testPersonalLocalDiscoveryModelStopPlaybackAndSearchTeardown() async {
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
        XCTAssertNotNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1)

        model.query = "turn"
        await model.search(using: client)
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
    }
}
