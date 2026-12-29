import AVFoundation
import AVKit
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

@MainActor
final class AsyncSearchAndPlaybackRaceTests: XCTestCase {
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
                url: URL(fileURLWithPath: path),
                wasStale: false,
                refreshedData: nil
            )
        }
    }

    @MainActor
    private final class FixedOpenPanelPresenter: OpenPanelPresenting {
        var nextURL: URL?

        func selectURL(
            title: String,
            prompt: String,
            canChooseFiles: Bool,
            canChooseDirectories: Bool,
            initialDirectory: URL?,
            showsHiddenFiles: Bool
        ) -> URL? {
            nextURL
        }
    }

    private final class RaceBarrierBridgeChild: BridgeChildController, @unchecked Sendable {
        private let lock = NSLock()
        private var running = false
        private var generation: UUID?
        private var nextFrame = Data()
        private var lastOperation: String?
        private let ackEntered = DispatchSemaphore(value: 0)
        private let ackRelease = DispatchSemaphore(value: 0)
        private let playbackEntered = DispatchSemaphore(value: 0)
        private let playbackRelease = DispatchSemaphore(value: 0)

        private var blockNextAck = false
        private var failNextAck = false
        private var blockNextPlayback = false
        private var nextPlaybackLocator: String? = "/synthetic/source.mov"
        private var nextPlaybackOccurrenceID = "occ-1"
        private var nextPlaybackRevisionID = "rev-1"

        var isRunning: Bool {
            lock.lock(); defer { lock.unlock() }
            return running
        }

        func setFailNextAck(_ fail: Bool) {
            lock.lock(); failNextAck = fail; lock.unlock()
        }

        func blockNextAcknowledgement() {
            lock.lock(); blockNextAck = true; lock.unlock()
        }

        func waitForAcknowledgement(timeout: TimeInterval = 2) -> Bool {
            ackEntered.wait(timeout: .now() + timeout) == .success
        }

        func releaseAcknowledgement() { ackRelease.signal() }

        func blockNextPlaybackResponse() {
            lock.lock(); blockNextPlayback = true; lock.unlock()
        }

        func waitForPlayback(timeout: TimeInterval = 2) -> Bool {
            playbackEntered.wait(timeout: .now() + timeout) == .success
        }

        func releasePlayback() { playbackRelease.signal() }

        func configurePlaybackResponse(
            locator: String?,
            occurrenceID: String = "occ-1",
            revisionID: String = "rev-1"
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
                  let operation = object["operation"] as? String,
                  let arguments = object["arguments"] as? [String: Any] else {
                throw BridgeError.invalidEnvelope
            }
            lock.lock()
            defer { lock.unlock() }
            guard running, self.generation == generation else { throw BridgeError.notRunning }
            lastOperation = operation

            let result: [String: Any]
            switch operation {
            case "search_personal_local_library":
                let query = (arguments["query"] as? String) ?? ""
                let digest = Self.sha256(query)
                let hits: [[String: Any]] = [[
                    "rank": 1, "score": 0.9, "generation_id": "g-1", "revision_id": "r-1",
                    "row_id": query == "A" ? 1 : 2, "expected_ordinal": 1,
                    "window_fingerprint": Self.sha256("window-\(query)"),
                    "occurrence_id": "occ-\(query)",
                    "source_revision_id": "sr-1",
                    "source_sha256": String(repeating: "a", count: 64),
                    "stream_index": 0, "start_pts": 0, "end_pts_exclusive": 1000,
                    "timebase_num": 1, "timebase_den": 1000,
                    "processor_receipt": ["processor_id": "synthetic"],
                    "policy": ["policy_id": "synthetic"],
                    "evidence_class": "MATCHED",
                    "binding_eligible": true,
                ]]
                result = [
                    "status": "OK",
                    "query": query,
                    "query_id": "q-\(query)",
                    "snapshot_sha256": String(repeating: "b", count: 64),
                    "query_sha256": digest,
                    "compatibility_sha256": String(repeating: "c", count: 64),
                    "hits": hits,
                ]
            case "media_accept_snapshot":
                let queryID = (arguments["query_id"] as? String) ?? "q-unknown"
                let shouldFail = failNextAck
                failNextAck = false
                if shouldFail {
                    result = ["status": "ERROR", "error_code": "ACK_FAILED"]
                } else {
                    result = ["status": "OK", "query_id": queryID, "accepted_hit_count": 1]
                }
            case "media_manifest":
                result = ["status": "UNAVAILABLE"]
            case "source_identity_playback":
                let locatorValue: Any = nextPlaybackLocator ?? NSNull()
                result = [
                    "status": "OK",
                    "availability": "AVAILABLE",
                    "occurrence_id": nextPlaybackOccurrenceID,
                    "occurrence_identity_state": "VERIFIED",
                    "custody_state": "PRESERVED",
                    "source_revision_id": nextPlaybackRevisionID,
                    "source_locator": locatorValue,
                    "playback_identity_continuity": "NOT_ESTABLISHED",
                    "error_code": NSNull(),
                ]
            default:
                result = ["status": "OK"]
            }

            let envelope: [String: Any] = [
                "protocol_version": 1,
                "request_id": requestID,
                "status": "OK",
                "result": result,
            ]
            var data = try JSONSerialization.data(withJSONObject: envelope)
            data.append(0x0a)
            nextFrame = data
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.lock()
            guard running, self.generation == generation else {
                lock.unlock()
                throw BridgeError.notRunning
            }
            let frame = nextFrame
            nextFrame = Data()
            let shouldBlockAck = lastOperation == "media_accept_snapshot" && blockNextAck
            if shouldBlockAck { blockNextAck = false }
            let shouldBlockPlayback = lastOperation == "source_identity_playback" && blockNextPlayback
            if shouldBlockPlayback { blockNextPlayback = false }
            lock.unlock()

            if shouldBlockAck {
                ackEntered.signal()
                _ = ackRelease.wait(timeout: .now() + 5)
            }
            if shouldBlockPlayback {
                playbackEntered.signal()
                _ = playbackRelease.wait(timeout: .now() + 5)
            }
            return frame
        }

        func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
            lock.lock()
            running = false
            lock.unlock()
            ackRelease.signal()
            playbackRelease.signal()
            return true
        }

        @discardableResult
        func cleanupAfterExit(generation: UUID?) -> Bool {
            lock.lock(); running = false; self.generation = nil; lock.unlock()
            return true
        }

        private static func sha256(_ value: String) -> String {
            SHA256.hash(data: Data(value.utf8)).map { String(format: "%02x", $0) }.joined()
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

    private func makePersonalLocalModel(child: RaceBarrierBridgeChild) -> DiscoveryModel {
        let model = DiscoveryModel(
            launcherArguments: [
                "--workspace-root", "/isolated/ws",
                "--personal-local-library-search-authorization-record", "/trusted/authorization.json",
                "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
                "--personal-local-library-model-root", "/trusted/model",
                "--personal-local-library-model-revision", "revision-1",
                "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
                "--personal-local-library-processor-digest", "processor-digest-1",
                "--media-presentation-config", "/trusted/media.json",
                "--expected-media-presentation-config-sha256", String(repeating: "d", count: 64),
            ],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true }
        )
        model.discoverSearchMode = .personalLocal
        return model
    }

    private func makeVideoHit(vectorRowID: Int) -> BridgeVideoHit {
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

    private func makeVerifiedCandidate(pointKey: String) throws -> BridgeCandidate {
        let json = Data("""
        {"rank":1,"score":0.9,"point_key":"\(pointKey)","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["synthetic"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}
        """.utf8)
        return try JSONDecoder().decode(BridgeCandidate.self, from: json)
    }

    private func makeLibrarySource(occurrenceID: String, revisionID: String = "rev-1") throws -> BridgeSource {
        let json = Data("""
        {"occurrence_id":"\(occurrenceID)","occurrence_identity_state":"VERIFIED","revision_id":"\(revisionID)","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"NOT_OBSERVED","playback_state":"AVAILABLE"}
        """.utf8)
        return try JSONDecoder().decode(BridgeSource.self, from: json)
    }

    private func waitUntil(_ condition: () -> Bool, timeout: TimeInterval = 3) async {
        let deadline = Date().addingTimeInterval(timeout)
        while !condition() && Date() < deadline {
            try? await Task.sleep(for: .milliseconds(5))
        }
    }

    // MARK: - 1. Personal Local search acceptance races

    func testFailedPersonalLocalAcknowledgementPreservesPriorAcceptanceAndMediaGeneration() async {
        let child = RaceBarrierBridgeChild()
        let model = makePersonalLocalModel(child: child)

        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()

        let priorAcknowledged = model.acknowledgedPersonalLocalAcceptance
        let priorLive = model.livePersonalLocalMediaAcceptance
        let priorGeneration = model.mediaRequestGeneration
        XCTAssertNotNil(priorAcknowledged)
        XCTAssertEqual(priorLive, priorAcknowledged)

        // Retry same query with failing acknowledgement: both acceptance fields and generation stay intact.
        child.setFailNextAck(true)
        await model.searchPersonalLocal()

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)
        XCTAssertEqual(model.livePersonalLocalMediaAcceptance, priorLive)
        XCTAssertEqual(model.mediaRequestGeneration, priorGeneration)
        XCTAssertTrue(model.personalLocalStatus.contains("Search acknowledgement failed"))

        // New query whose acknowledgement fails must still preserve prior acknowledged acceptance for saves.
        model.personalLocalQuery = "B"
        child.setFailNextAck(true)
        await model.searchPersonalLocal()

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)
        XCTAssertEqual(model.personalLocalAcceptance, priorAcknowledged)
        XCTAssertTrue(model.personalLocalStatus.contains("Search acknowledgement failed"))
    }

    func testStalePersonalLocalAcknowledgementDoesNotOverwritePriorAcknowledgedAcceptance() async {
        let child = RaceBarrierBridgeChild()
        let model = makePersonalLocalModel(child: child)

        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let priorAcknowledged = model.acknowledgedPersonalLocalAcceptance
        XCTAssertEqual(priorAcknowledged?.query, "A")

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgement()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)

        model.personalLocalQuery = "C"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)
        XCTAssertEqual(model.personalLocalAcceptance, priorAcknowledged)
        XCTAssertNil(model.livePersonalLocalMediaAcceptance)
        XCTAssertFalse(model.isWorking)
    }

    // MARK: - 2. Per-callsite stale playback callback races

    func testVideoPlaybackStaleReturnDoesNotClobberStateAndReleasesUnusedLease() async {
        let sourceURL = URL(fileURLWithPath: "/synthetic/video-root")
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: StaticBookmarkCodec())
        let panel = FixedOpenPanelPresenter()
        panel.nextURL = sourceURL

        let child = RaceBarrierBridgeChild()
        child.configurePlaybackResponse(locator: sourceURL.appendingPathComponent("clip.mov").path)
        let segmentGate = AsyncGate()
        let validSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
        )
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: { _ in
                await segmentGate.wait()
                return [validSegment]
            },
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )
        model.chooseSourceDirectory()

        let hit1 = makeVideoHit(vectorRowID: 1)
        let hit2 = makeVideoHit(vectorRowID: 2)
        model.selectedVideoHit = hit1
        model.playVideoHitOriginalSource(hit1)

        await waitUntil { segmentGate.hasEntered }
        XCTAssertTrue(segmentGate.hasEntered)
        // Bridge lease + pending playback lease = 2 active references while mapping tracks.
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        // Simulate a newer request superseding hit1 while hit1 is still mapping track segments.
        let newerPlayer = AVPlayer()
        let newerOwner = PlaybackPresentationOwner.candidate("video-hit:\(hit2.id)")
        let newerRequestID = UUID()
        model.selectedVideoHit = hit2
        model.activeVideoPlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: newerOwner)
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
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: StaticBookmarkCodec())
        let panel = FixedOpenPanelPresenter()
        panel.nextURL = sourceURL

        let child = RaceBarrierBridgeChild()
        child.configurePlaybackResponse(locator: sourceURL.appendingPathComponent("cand.mov").path)
        let segmentGate = AsyncGate()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: { _ in
                await segmentGate.wait()
                return [] // Triggers SourcePlaybackMapper.Failure.unmapped
            },
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )
        model.chooseSourceDirectory()

        let cand1 = try makeVerifiedCandidate(pointKey: "pk-1")
        let cand2 = try makeVerifiedCandidate(pointKey: "pk-2")
        model.selectedCandidate = cand1
        model.playPreview()

        await waitUntil { segmentGate.hasEntered }
        XCTAssertTrue(segmentGate.hasEntered)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)

        // Supersede cand1 while previewTarget is in flight.
        let newerPlayer = AVPlayer()
        let newerOwner = PlaybackPresentationOwner.candidate(cand2.playbackOwnerID)
        let newerRequestID = UUID()
        model.selectedCandidate = cand2
        model.activeCandidatePlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: newerOwner)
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
        let child = RaceBarrierBridgeChild()
        child.configurePlaybackResponse(locator: "/synthetic/source-1.mov", occurrenceID: "occ-1", revisionID: "rev-1")
        child.blockNextPlaybackResponse()

        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() }
        )
        let source1 = try makeLibrarySource(occurrenceID: "occ-1")
        let source2 = try makeLibrarySource(occurrenceID: "occ-2")

        model.playLibrarySource(source1)
        let entered = await Task.detached { child.waitForPlayback() }.value
        XCTAssertTrue(entered)

        // Supersede with a newer source playback request ID and active player.
        let newerPlayer = AVPlayer()
        let newerOwner = PlaybackPresentationOwner.library(source2.presentationIdentity)
        let newerRequestID = UUID()
        model.activeSourcePlaybackID = newerRequestID
        model.bindPlayerForTesting(newerPlayer, to: newerOwner)
        model.previewStatus = "Newer source playback active."

        child.releasePlayback()
        try? await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === newerPlayer)
        XCTAssertEqual(model.previewStatus, "Newer source playback active.")
        XCTAssertTrue(model.isWorking, "Stale source playback must not reset isWorking for newer request.")
        XCTAssertEqual(model.activeSourcePlaybackID, newerRequestID)
    }

    // MARK: - 3. Explicit AVPlayer teardown across transitions

    func testSelectLibrarySourceClearsActivePlayerAndReleasesPlaybackLease() async throws {
        let sourceURL = URL(fileURLWithPath: "/synthetic/library-root")
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: StaticBookmarkCodec())
        let panel = FixedOpenPanelPresenter()
        panel.nextURL = sourceURL

        let child = RaceBarrierBridgeChild()
        child.configurePlaybackResponse(
            locator: sourceURL.appendingPathComponent("library-clip.mov").path,
            occurrenceID: "occ-1",
            revisionID: "rev-1"
        )
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )
        model.chooseSourceDirectory()

        let source1 = try makeLibrarySource(occurrenceID: "occ-1")
        let source2 = try makeLibrarySource(occurrenceID: "occ-2")

        model.playLibrarySource(source1)
        await waitUntil { !model.isWorking }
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
        let accessor = TrackingResourceAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let model = PersonalLocalDiscoveryModel(
            accessManager: accessManager,
            authorizedURLsProvider: { [sourceURL] }
        )

        let queryDigest = SHA256.hash(data: Data("turn".utf8)).map { String(format: "%02x", $0) }.joined()
        let eligibleHit = PersonalLocalSearchHit(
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
                hits: [eligibleHit]
            ),
            playbackResponse: PersonalLocalPlaybackResponse(
                status: "OK", availability: "AVAILABLE", occurrence_id: "occ-1",
                occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
                source_revision_id: "rev-1",
                source_locator: sourceURL.appendingPathComponent("clip.mov").path,
                playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
            )
        )

        // 1. Direct stopPlayback() (used by .onDisappear) clears player, invalidates controller, and releases lease.
        await model.playOriginalSource(for: eligibleHit, using: client)
        XCTAssertNotNil(model.player)
        XCTAssertNotNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1)

        model.stopPlayback()
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)

        // 2. Starting a new search(using:) stops active playback, invalidates controller, and releases lease.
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
