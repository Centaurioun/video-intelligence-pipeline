import AVKit
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

@MainActor
final class AsyncSearchPlaybackRaceTests: XCTestCase {
    private final class MockResourceAccessor: SecurityScopedResourceAccessor, @unchecked Sendable {
        func startAccessing(_ url: URL) -> Bool { true }
        func stopAccessing(_ url: URL) {}
    }

    private final class AsyncGate: @unchecked Sendable {
        private let lock = NSLock()
        private var entered = false
        private var waiter: CheckedContinuation<Void, Never>?
        private var releaseContinuation: CheckedContinuation<Void, Never>?
        private var released = false

        func waitUntilEntered() async {
            let alreadyEntered: Bool = lock.withLock { entered }
            if alreadyEntered { return }
            await withCheckedContinuation { continuation in
                lock.lock()
                if entered {
                    lock.unlock()
                    continuation.resume()
                    return
                }
                waiter = continuation
                lock.unlock()
            }
        }

        func enterAndWait() async {
            await withCheckedContinuation { continuation in
                lock.lock()
                entered = true
                let pendingWaiter = waiter
                waiter = nil
                if released {
                    lock.unlock()
                    pendingWaiter?.resume()
                    continuation.resume()
                    return
                }
                releaseContinuation = continuation
                lock.unlock()
                pendingWaiter?.resume()
            }
        }

        func release() {
            lock.lock()
            released = true
            let pending = releaseContinuation
            releaseContinuation = nil
            lock.unlock()
            pending?.resume()
        }
    }

    private final class RaceBridgeChild: BridgeChildController, @unchecked Sendable {
        private let lock = NSLock()
        private var running = false
        private var generation: UUID?
        private var nextFrame = Data()
        private let ackEntered = DispatchSemaphore(value: 0)
        private let ackRelease = DispatchSemaphore(value: 0)
        private let playbackEntered = DispatchSemaphore(value: 0)
        private let playbackRelease = DispatchSemaphore(value: 0)
        private var blockNextAck = false
        private var failNextAck = false
        private var blockNextPlayback = false
        var playbackSourceLocator = "/private/tmp/vip-race-sources/clip.mov"

        var isRunning: Bool { lock.withLock { running } }

        func blockNextAcknowledgement() { lock.withLock { blockNextAck = true } }
        func failNextAcknowledgement() { lock.withLock { failNextAck = true } }
        func blockNextPlaybackResponse() { lock.withLock { blockNextPlayback = true } }

        func waitForAcknowledgement(timeout: TimeInterval = 2) -> Bool {
            ackEntered.wait(timeout: .now() + timeout) == .success
        }

        func releaseAcknowledgement() { ackRelease.signal() }

        func waitForPlayback(timeout: TimeInterval = 2) -> Bool {
            playbackEntered.wait(timeout: .now() + timeout) == .success
        }

        func releasePlayback() { playbackRelease.signal() }

        func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
            lock.withLock {
                running = true
                self.generation = generation
            }
            return generation
        }

        func writeRequest(_ request: Data, generation: UUID) throws {
            guard let json = try JSONSerialization.jsonObject(with: request) as? [String: Any],
                  let operation = json["operation"] as? String else {
                throw BridgeError.invalidPayload
            }
            let requestID = json["request_id"] as? String ?? "req-1"
            let arguments = json["arguments"] as? [String: Any] ?? [:]
            let payload = responsePayload(for: operation, requestID: requestID, arguments: arguments)
            var data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
            data.append(0x0a)
            lock.withLock { nextFrame = data }
        }

        private func responsePayload(
            for operation: String, requestID: String, arguments: [String: Any]
        ) -> [String: Any] {
            switch operation {
            case "personal_local_library_search":
                return personalLocalSearchPayload(requestID: requestID, arguments: arguments)
            case "media_accept_snapshot":
                return mediaAcceptSnapshotPayload(requestID: requestID, arguments: arguments)
            case "source_identity_playback":
                return sourceIdentityPlaybackPayload(requestID: requestID, arguments: arguments)
            case "media_manifest":
                return [
                    "protocol_version": 1, "request_id": requestID, "status": "UNAVAILABLE",
                    "result": ["status": "UNAVAILABLE"],
                ]
            default:
                return ["protocol_version": 1, "request_id": requestID, "status": "OK", "result": ["status": "OK"]]
            }
        }

        private func personalLocalSearchPayload(requestID: String, arguments: [String: Any]) -> [String: Any] {
            let query = arguments["query"] as? String ?? ""
            let digest = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
            let hit: [String: Any] = [
                "rank": 1, "score": 0.91, "generation_id": "gen-1", "revision_id": "rev-1",
                "row_id": 1, "expected_ordinal": 1, "window_fingerprint": "win-\(query)",
                "occurrence_id": "occ-\(query)", "source_revision_id": "src-rev-\(query)",
                "source_sha256": String(repeating: "a", count: 64), "stream_index": 0,
                "start_pts": 9001, "end_pts_exclusive": 18001, "timebase_num": 1001, "timebase_den": 30000,
                "processor_receipt": ["processor_id": "synthetic"], "policy": ["sampling_policy_id": "synthetic"],
                "evidence_class": "MATCHED", "binding_eligible": true,
            ]
            return [
                "protocol_version": 1, "request_id": requestID, "status": "OK",
                "result": [
                    "status": "OK", "query": query, "query_id": "q-\(query)",
                    "snapshot_sha256": String(repeating: "b", count: 64),
                    "query_sha256": digest,
                    "compatibility_sha256": String(repeating: "c", count: 64),
                    "hits": [hit],
                ],
            ]
        }

        private func waitIfAckBlocked() {
            let shouldBlock = lock.withLock {
                defer { blockNextAck = false }
                return blockNextAck
            }
            guard shouldBlock else { return }
            ackEntered.signal()
            _ = ackRelease.wait(timeout: .now() + 5)
        }

        private func mediaAcceptSnapshotPayload(requestID: String, arguments: [String: Any]) -> [String: Any] {
            waitIfAckBlocked()
            let shouldFail = lock.withLock {
                defer { failNextAck = false }
                return failNextAck
            }
            if shouldFail {
                return [
                    "protocol_version": 1, "request_id": requestID, "status": "ERROR",
                    "error_code": "ACK_FAILED",
                ]
            }
            let queryID = arguments["query_id"] as? String ?? "q"
            let count = arguments["accepted_hit_count"] as? Int ?? 1
            return [
                "protocol_version": 1, "request_id": requestID, "status": "OK",
                "result": ["status": "OK", "query_id": queryID, "accepted_hit_count": count],
            ]
        }

        private func waitIfPlaybackBlocked() {
            let shouldBlock = lock.withLock {
                defer { blockNextPlayback = false }
                return blockNextPlayback
            }
            guard shouldBlock else { return }
            playbackEntered.signal()
            _ = playbackRelease.wait(timeout: .now() + 5)
        }

        private func sourceIdentityPlaybackPayload(requestID: String, arguments: [String: Any]) -> [String: Any] {
            waitIfPlaybackBlocked()
            let occurrenceID = arguments["occurrence_id"] as? String ?? "occ-1"
            let revisionID = arguments["source_revision_id"] as? String ?? "rev-1"
            return [
                "protocol_version": 1, "request_id": requestID, "status": "OK",
                "result": [
                    "status": "OK", "availability": "AVAILABLE",
                    "occurrence_id": occurrenceID, "occurrence_identity_state": "VERIFIED",
                    "custody_state": "PRESERVED", "source_revision_id": revisionID,
                    "source_locator": playbackSourceLocator,
                    "playback_identity_continuity": "NOT_ESTABLISHED",
                ],
            ]
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.withLock {
                let data = nextFrame
                nextFrame = Data()
                return data
            }
        }

        func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
            lock.withLock { running = false }
            return true
        }

        @discardableResult
        func cleanupAfterExit(generation: UUID?) -> Bool {
            lock.withLock { running = false }
            return true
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

    private static let contiguousSegments = [
        PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1))
        ),
    ]

    private func makeModel(
        child: RaceBridgeChild,
        accessManager: SecurityScopedAccessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor()),
        makePlaybackPlayer: @escaping (URL) -> AVPlayer = { _ in AVPlayer() },
        seekPlaybackPlayer: @escaping @MainActor (AVPlayer, CMTime) async -> Bool = { _, _ in true },
        loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])? = { _ in
            AsyncSearchPlaybackRaceTests.contiguousSegments
        },
        includeMediaPresentation: Bool = true
    ) -> DiscoveryModel {
        let baseArguments = [
            "--ephemeral-preferences",
            "--personal-local-library-search-authorization-record", "/synthetic/auth.json",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/synthetic/model",
            "--personal-local-library-model-revision", "rev-1",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest-1",
        ]
        let mediaArguments = includeMediaPresentation ? [
            "--media-presentation-config", "/synthetic/media.json",
            "--expected-media-presentation-config-sha256", String(repeating: "d", count: 64),
        ] : []
        let model = DiscoveryModel(
            launcherArguments: baseArguments + mediaArguments,
            bridge: PythonBridge(controller: child, parentEnvironmentProvider: { ["VIP_WORKSPACE": "/synthetic/ws"] }),
            makePlaybackPlayer: makePlaybackPlayer,
            seekPlaybackPlayer: seekPlaybackPlayer,
            loadPlaybackTrackSegments: loadPlaybackTrackSegments,
            accessManager: accessManager
        )
        model.discoverSearchMode = .personalLocal
        return model
    }

    private func makeSyntheticVideoHit(vectorRowID: Int = 1) -> BridgeVideoHit {
        BridgeVideoHit(
            rank: 1, score: 0.9, representation_kind: "VIDEO_WINDOW",
            generation_id: "g-1", revision_id: "r-1", video_space_id: "vs-1",
            vector_row_id: vectorRowID, expected_ordinal: 0,
            window_fingerprint: String(repeating: "d", count: 64),
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, start_pts: 9001, end_pts_exclusive: 18001,
            timebase_num: 1001, timebase_den: 30000,
            evidence_class: "MATCHED", binding_eligible: true,
            occurrence_id: "occ-1", source_revision_id: "rev-1", occurrence_bindings: nil
        )
    }

    private func makeSyntheticVerifiedCandidate(pointKey: String = "pk-1") throws -> BridgeCandidate {
        let json = Data("""
        {"rank":1,"score":0.9,"point_key":"\(pointKey)","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["synthetic"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}
        """.utf8)
        return try JSONDecoder().decode(BridgeCandidate.self, from: json)
    }

    private func makeSyntheticSource(occurrenceID: String, revisionID: String = "rev-1") throws -> BridgeSource {
        let json = Data("""
        {"occurrence_id":"\(occurrenceID)","occurrence_identity_state":"VERIFIED","revision_id":"\(revisionID)","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"NOT_OBSERVED","playback_state":"AVAILABLE"}
        """.utf8)
        return try JSONDecoder().decode(BridgeSource.self, from: json)
    }

    // MARK: - Transactional DiscoveryPersonalSearch acceptance tests

    func testPersonalLocalSearchKeepsAcceptanceIntactWhenAcknowledgementFails() async {
        let child = RaceBridgeChild()
        let model = makeModel(child: child)
        model.personalLocalQuery = "A"

        await model.searchPersonalLocal()
        let priorAcceptance = model.acknowledgedPersonalLocalAcceptance
        let priorLiveAcceptance = model.livePersonalLocalMediaAcceptance
        let priorHits = model.personalLocalHits
        XCTAssertNotNil(priorAcceptance)
        XCTAssertEqual(priorAcceptance, priorLiveAcceptance)

        child.failNextAcknowledgement()
        await model.searchPersonalLocal()

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcceptance)
        XCTAssertEqual(model.livePersonalLocalMediaAcceptance, priorLiveAcceptance)
        XCTAssertEqual(model.personalLocalHits, priorHits)
        XCTAssertEqual(model.personalLocalStatus, "Showing previous accepted results. Search acknowledgement failed.")
        XCTAssertFalse(model.isWorking)
    }

    func testPersonalLocalSearchDoesNotOverwriteAcceptanceWhenStaleAcknowledgementCompletes() async throws {
        let child = RaceBridgeChild()
        let model = makeModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let priorAcceptance = model.acknowledgedPersonalLocalAcceptance
        XCTAssertEqual(priorAcceptance?.query, "A")

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgement()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)

        model.personalLocalQuery = "C"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcceptance)
        XCTAssertNil(model.livePersonalLocalMediaAcceptance)
        XCTAssertEqual(model.personalLocalAcceptance, priorAcceptance)
        XCTAssertFalse(model.isWorking)
    }

    // MARK: - Shared PlaybackRequestCoordinator & stale callback tests

    func testPlaybackRequestCoordinatorMonotonicTokensAndInvalidation() {
        let model = makeModel(child: RaceBridgeChild())
        let ownerA = PlaybackPresentationOwner.candidate("owner-a")
        let ownerB = PlaybackPresentationOwner.candidate("owner-b")

        let tokenA = model.beginPlaybackRequest(for: ownerA)
        XCTAssertTrue(model.isCurrentPlaybackRequest(tokenA))
        XCTAssertTrue(model.isWorking)

        model.clearPlayer()
        XCTAssertFalse(model.isCurrentPlaybackRequest(tokenA))
        XCTAssertFalse(model.isWorking)

        let tokenB = model.beginPlaybackRequest(for: ownerB)
        XCTAssertGreaterThan(tokenB.generation, tokenA.generation)
        XCTAssertTrue(model.isCurrentPlaybackRequest(tokenB))
        XCTAssertTrue(model.isWorking)

        // Stale completion for tokenA must not clear isWorking owned by tokenB.
        model.finishPlaybackRequest(tokenA)
        XCTAssertTrue(model.isCurrentPlaybackRequest(tokenB))
        XCTAssertTrue(model.isWorking)

        // preparePlayback(for:) must automatically invalidate tokenB.
        model.preparePlayback(for: ownerA)
        XCTAssertFalse(model.isCurrentPlaybackRequest(tokenB))
        XCTAssertFalse(model.isWorking)
    }

    func testStalePlayVideoHitOriginalSourceDoesNotClobberActivePlayerStatusOrIsWorking() async throws {
        let gate = AsyncGate()
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let sourceDir = URL(fileURLWithPath: "/private/tmp/vip-race-sources", isDirectory: true)
        let child = RaceBridgeChild()
        let model = makeModel(
            child: child,
            accessManager: accessManager,
            loadPlaybackTrackSegments: { _ in
                await gate.enterAndWait()
                return AsyncSearchPlaybackRaceTests.contiguousSegments
            }
        )
        model.resolvedBookmarkURLs[.sourceDirectory] = sourceDir

        let hit = makeSyntheticVideoHit()
        model.selectedVideoHit = hit
        model.playVideoHitOriginalSource(hit)
        await gate.waitUntilEntered()
        // Bridge lease (1) + pending playback lease (1) == 2 while in flight.
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 2)

        // Supersede request with a new active request and bound player.
        let replacementOwner = PlaybackPresentationOwner.candidate("replacement")
        let replacementToken = model.beginPlaybackRequest(for: replacementOwner)
        let replacementPlayer = AVPlayer()
        model.bindPlayerForTesting(replacementPlayer, to: replacementOwner)
        model.previewStatus = "Replacement playback active."

        gate.release()
        try await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === replacementPlayer)
        XCTAssertEqual(model.previewStatus, "Replacement playback active.")
        XCTAssertTrue(model.isWorking)
        XCTAssertTrue(model.isCurrentPlaybackRequest(replacementToken))
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 1, "Stale video-hit request must release its unused playback lease, leaving only the bridge lease.")
        model.finishPlaybackRequest(replacementToken)
    }

    func testStalePlayPreviewDoesNotClobberActivePlayerStatusOrIsWorking() async throws {
        let gate = AsyncGate()
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let sourceDir = URL(fileURLWithPath: "/private/tmp/vip-race-sources", isDirectory: true)
        let child = RaceBridgeChild()
        let model = makeModel(
            child: child,
            accessManager: accessManager,
            loadPlaybackTrackSegments: { _ in
                await gate.enterAndWait()
                throw SourcePlaybackMapper.Failure.unsupported
            }
        )
        model.resolvedBookmarkURLs[.sourceDirectory] = sourceDir

        model.selectedCandidate = try makeSyntheticVerifiedCandidate()
        model.playPreview()
        await gate.waitUntilEntered()
        // Bridge lease (1) + pending playback lease (1) == 2 while in flight.
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 2)

        let replacementOwner = PlaybackPresentationOwner.candidate("replacement-preview")
        let replacementToken = model.beginPlaybackRequest(for: replacementOwner)
        let replacementPlayer = AVPlayer()
        model.bindPlayerForTesting(replacementPlayer, to: replacementOwner)
        model.previewStatus = "Newer preview active."

        gate.release()
        try await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === replacementPlayer)
        XCTAssertEqual(model.previewStatus, "Newer preview active.")
        XCTAssertTrue(model.isWorking)
        XCTAssertTrue(model.isCurrentPlaybackRequest(replacementToken))
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 1, "Stale preview request must release its unused playback lease, leaving only the bridge lease.")
        model.finishPlaybackRequest(replacementToken)
    }

    func testStalePlayLibrarySourceDoesNotClearIsWorkingOrClobberActivePlayer() async throws {
        let child = RaceBridgeChild()
        child.blockNextPlaybackResponse()
        let model = makeModel(child: child, includeMediaPresentation: false)
        let source1 = try makeSyntheticSource(occurrenceID: "occ-1")

        model.playLibrarySource(source1)
        let entered = await Task.detached { child.waitForPlayback() }.value
        XCTAssertTrue(entered)

        let replacementOwner = PlaybackPresentationOwner.candidate("newer-request")
        let replacementToken = model.beginPlaybackRequest(for: replacementOwner)
        let replacementPlayer = AVPlayer()
        model.bindPlayerForTesting(replacementPlayer, to: replacementOwner)
        model.previewStatus = "Active replacement player."

        child.releasePlayback()
        try await Task.sleep(for: .milliseconds(50))

        XCTAssertTrue(model.player === replacementPlayer)
        XCTAssertEqual(model.previewStatus, "Active replacement player.")
        XCTAssertTrue(model.isWorking)
        XCTAssertTrue(model.isCurrentPlaybackRequest(replacementToken))
        model.finishPlaybackRequest(replacementToken)
    }

    // MARK: - Teardown transition tests

    func testSelectLibrarySourceClearsActivePlayerAndReleasesLease() throws {
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let sourceDir = URL(fileURLWithPath: "/private/tmp/vip-race-sources", isDirectory: true)
        let model = makeModel(child: RaceBridgeChild(), accessManager: accessManager, includeMediaPresentation: false)
        model.resolvedBookmarkURLs[.sourceDirectory] = sourceDir

        let source1 = try makeSyntheticSource(occurrenceID: "occ-1")
        let source2 = try makeSyntheticSource(occurrenceID: "occ-2")
        model.selectLibrarySource(source1)
        let lease = model.acquirePlaybackLeaseForTesting(url: sourceDir.appendingPathComponent("clip.mov"))
        model.bindPlayer(AVPlayer(), to: .library(source1.presentationIdentity), accessLease: lease)
        XCTAssertNotNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 1)

        model.selectLibrarySource(source2)

        XCTAssertNil(model.player)
        XCTAssertNil(model.playerPresentationOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 0)
    }

    func testPersonalLocalDiscoveryModelSearchAndStopPlaybackTeardown() async {
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let sourceDir = URL(fileURLWithPath: "/private/tmp/vip-race-sources", isDirectory: true)
        let model = PersonalLocalDiscoveryModel(
            accessManager: accessManager,
            authorizedURLsProvider: { [sourceDir] }
        )
        let hit = PersonalLocalSearchHit(
            rank: 1, score: 0.9, generation_id: "gen-1", revision_id: "rev-1",
            row_id: 1, expected_ordinal: 1, window_fingerprint: "win-1",
            occurrence_id: "occ-1", source_revision_id: "rev-1",
            source_sha256: String(repeating: "a", count: 64), stream_index: 0,
            start_pts: 9001, end_pts_exclusive: 18001, timebase_num: 1001, timebase_den: 30000,
            processor_receipt: ["processor_id": .string("synthetic")],
            policy: ["sampling_policy_id": .string("synthetic")],
            evidence_class: "MATCHED", binding_eligible: true
        )
        let query = "turn"
        let queryDigest = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
        let client = StubPersonalClient(
            searchResponse: PersonalLocalSearchResponse(
                status: "OK", error_code: nil, query: query, query_id: "q-1",
                snapshot_sha256: String(repeating: "b", count: 64),
                query_sha256: queryDigest,
                compatibility_sha256: String(repeating: "c", count: 64),
                hits: [hit]
            ),
            playbackResponse: PersonalLocalPlaybackResponse(
                status: "OK", availability: "AVAILABLE", occurrence_id: "occ-1",
                occurrence_identity_state: "VERIFIED", custody_state: "PRESERVED",
                source_revision_id: "rev-1",
                source_locator: sourceDir.appendingPathComponent("clip.mov").path,
                playback_identity_continuity: "NOT_ESTABLISHED", error_code: nil
            )
        )

        await model.playOriginalSource(for: hit, using: client)
        XCTAssertNotNil(model.player)
        XCTAssertNotNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 1)

        model.stopPlayback()
        XCTAssertNil(model.player)
        XCTAssertNil(model.playbackController.currentOwner)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 0)

        await model.playOriginalSource(for: hit, using: client)
        let priorToken = model.playbackController.playbackToken
        let priorOwner = try? XCTUnwrap(model.playbackController.currentOwner)
        XCTAssertNotNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 1)

        model.query = query
        await model.search(using: client)
        XCTAssertNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceDir), 0)
        if let priorOwner {
            XCTAssertFalse(model.playbackController.isCurrent(token: priorToken, owner: priorOwner))
        }
    }
}
