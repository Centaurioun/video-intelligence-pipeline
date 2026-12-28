import Foundation
import XCTest
@testable import VIPDesktop

private final class StubRecoveryBookmarkCodec: SecurityScopedBookmarkCodec, @unchecked Sendable {
    private let lock = NSLock()
    var failingPaths: Set<String> = []
    private var urlByToken: [String: URL] = [:]
    private var nextID = 0

    func createBookmarkData(for url: URL) throws -> Data {
        lock.lock()
        defer { lock.unlock() }
        nextID += 1
        let token = "rec-bm:\(url.path):\(nextID)"
        urlByToken[token] = url
        return Data(token.utf8)
    }

    func resolveBookmarkData(_ data: Data) throws -> SecurityScopedResolvedBookmark {
        lock.lock()
        defer { lock.unlock() }
        let token = String(decoding: data, as: UTF8.self)
        guard let url = urlByToken[token], !failingPaths.contains(url.path) else {
            throw NSError(domain: NSCocoaErrorDomain, code: 260)
        }
        return SecurityScopedResolvedBookmark(url: url, wasStale: false, refreshedData: nil)
    }
}

@MainActor
private final class StubRecoveryOpenPanel: OpenPanelPresenting {
    var queuedURLs: [URL?] = []
    private(set) var callCount = 0

    func selectURL(
        title: String,
        prompt: String,
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL?,
        showsHiddenFiles: Bool
    ) -> URL? {
        callCount += 1
        return queuedURLs.isEmpty ? nil : queuedURLs.removeFirst()
    }
}

@MainActor
private final class RecordingRecoveryAnnouncer: GuidedRecoveryAnnouncing {
    private(set) var announcements: [String] = []

    func announce(_ message: String) {
        announcements.append(message)
    }
}

private final class StubRecoveryBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var currentConfig: BridgeLaunchConfiguration?
    private var currentGen: UUID?
    private var queuedResults: [[String: Any]] = []
    private var recordedOperations: [String] = []
    private var lastRequestID = "req-1"

    var isRunning: Bool {
        lock.lock()
        defer { lock.unlock() }
        return running
    }

    var operations: [String] {
        lock.lock()
        defer { lock.unlock() }
        return recordedOperations
    }

    func enqueueResult(_ result: [String: Any]) {
        lock.lock()
        queuedResults.append(result)
        lock.unlock()
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock()
        defer { lock.unlock() }
        if running, currentConfig == configuration, let currentGen { return currentGen }
        running = true
        currentConfig = configuration
        currentGen = generation
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let obj = try JSONSerialization.jsonObject(with: request) as? [String: Any] ?? [:]
        lock.lock()
        if let op = obj["operation"] as? String {
            recordedOperations.append(op)
        }
        if let reqID = obj["request_id"] as? String {
            lastRequestID = reqID
        }
        lock.unlock()
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        let requestID = lastRequestID
        let payload = queuedResults.isEmpty ? ["status": "OK"] : queuedResults.removeFirst()
        lock.unlock()
        let envelope: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "status": "OK",
            "result": payload,
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope)
        data.append(0x0a)
        return data
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock()
        running = false
        lock.unlock()
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock()
        running = false
        currentConfig = nil
        currentGen = nil
        lock.unlock()
        return true
    }
}

final class GuidedRecoveryCoordinatorTests: XCTestCase {
    private func decodeStatusReply(
        libraryID: String,
        state: String = "IDLE",
        availability: String = "AVAILABLE"
    ) throws -> ManagedLibraryReply {
        let jobFields = state == "IDLE" ? "" : #","job_id":"job-1""#
        let total = (state == "IDLE" || state == "PREPARING") ? 0 : 2
        let json = """
        {"status":"OK","library_id":"\(libraryID)","state":"\(state)"\(jobFields),"completed":0,"total":\(total),"coverage":"UNPUBLISHED","availability":"\(availability)","can_index":true}
        """
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
    }

    private func decodeRelinkReply(libraryID: String) throws -> ManagedLibraryReply {
        let json = #"{"status":"OK","library_id":"\#(libraryID)"}"#
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
    }

    @MainActor
    func testFIFOQueueOrderingDeduplicationAndRelinkVerification() async throws {
        let codec = StubRecoveryBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let panel = StubRecoveryOpenPanel()
        let announcer = RecordingRecoveryAnnouncer()
        let urlA = URL(fileURLWithPath: "/private/tmp/fixture_a_relocated", isDirectory: true)
        let urlB = URL(fileURLWithPath: "/private/tmp/fixture_b_relocated", isDirectory: true)
        panel.queuedURLs = [urlA, urlB]

        var recordedOps: [(BridgeOperation, String)] = []
        let coordinator = GuidedRecoveryCoordinator(
            dependencies: GuidedRecoveryDependencies(
                bookmarkStore: store,
                openPanelPresenter: panel,
                announcer: announcer
            ) { operation, args in
                let libID = args["library_id"] as? String ?? ""
                recordedOps.append((operation, libID))
                switch operation {
                case .library_relink:
                    return try self.decodeRelinkReply(libraryID: libID)
                case .library_status:
                    return try self.decodeStatusReply(libraryID: libID, availability: "AVAILABLE")
                default:
                    throw BridgeError.unsupportedOperation
                }
            }
        )

        coordinator.enqueueBookmarkFailure(
            BookmarkFailureReport(slot: .personalLibrary("lib-a"), reason: "Folder A moved.", displayName: "Fixture A")
        )
        coordinator.enqueueBookmarkFailure(
            BookmarkFailureReport(slot: .personalLibrary("lib-b"), reason: "Folder B moved.", displayName: "Fixture B")
        )
        coordinator.enqueueBookmarkFailure(
            BookmarkFailureReport(slot: .personalLibrary("lib-a"), reason: "Folder A still moved.", displayName: "Fixture A")
        )

        XCTAssertEqual(coordinator.state, .bookmarkDenied)
        XCTAssertEqual(coordinator.activeItem?.libraryID, "lib-a")
        XCTAssertEqual(coordinator.pendingItems.map(\.libraryID), ["lib-b"])
        XCTAssertEqual(coordinator.totalPendingCount, 2)
        XCTAssertTrue(announcer.announcements.first?.contains("Fixture A") == true)

        var verifiedIDs: [String] = []
        let firstOK = await coordinator.relinkActiveItem { libID, _ in
            verifiedIDs.append(libID)
        }
        XCTAssertTrue(firstOK)
        XCTAssertEqual(verifiedIDs, ["lib-a"])
        XCTAssertEqual(coordinator.activeItem?.libraryID, "lib-b")
        XCTAssertEqual(coordinator.totalPendingCount, 1)
        XCTAssertEqual(coordinator.state, .bookmarkDenied)

        let secondOK = await coordinator.relinkActiveItem { libID, _ in
            verifiedIDs.append(libID)
        }
        XCTAssertTrue(secondOK)
        XCTAssertEqual(verifiedIDs, ["lib-a", "lib-b"])
        XCTAssertNil(coordinator.activeItem)
        XCTAssertEqual(coordinator.state, .healthy)
        XCTAssertEqual(recordedOps.map(\.0), [.library_relink, .library_status, .library_relink, .library_status])
        XCTAssertTrue(announcer.announcements.contains { $0.contains("Recovery complete for Fixture A") })
        XCTAssertTrue(announcer.announcements.contains { $0.contains("Recovery complete for Fixture B") })
    }

    @MainActor
    func testVolumeOfflineRetryAndRelinkVerificationFailureGuidance() async throws {
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: StubRecoveryBookmarkCodec())
        let panel = StubRecoveryOpenPanel()
        let announcer = RecordingRecoveryAnnouncer()
        let relocated = URL(fileURLWithPath: "/private/tmp/fixture_offline_relinked", isDirectory: true)
        panel.queuedURLs = [relocated]

        var availabilityToReturn = "OFFLINE"
        let coordinator = GuidedRecoveryCoordinator(
            dependencies: GuidedRecoveryDependencies(
                bookmarkStore: store,
                openPanelPresenter: panel,
                announcer: announcer
            ) { operation, args in
                let libID = args["library_id"] as? String ?? ""
                if operation == .library_relink {
                    return try self.decodeRelinkReply(libraryID: libID)
                }
                return try self.decodeStatusReply(libraryID: libID, availability: availabilityToReturn)
            }
        )

        coordinator.reportVolumeOffline(
            OfflineVolumeReport(libraryID: "lib-ext", displayName: "External Drive", reason: "Drive disconnected.")
        )
        XCTAssertEqual(coordinator.state, .volumeOffline)

        let failedRelink = await coordinator.relinkActiveItem()
        XCTAssertFalse(failedRelink)
        if case .failed(let message) = coordinator.state {
            XCTAssertTrue(message.contains("still offline"))
        } else {
            XCTFail("Expected .failed state when post-relink status remains OFFLINE")
        }
        XCTAssertTrue(announcer.announcements.contains { $0.contains("Recovery failed for External Drive") })

        availabilityToReturn = "AVAILABLE"
        let retryOK = await coordinator.retryActiveVolume()
        XCTAssertTrue(retryOK)
        XCTAssertEqual(coordinator.state, .healthy)
        XCTAssertNil(coordinator.activeItem)
        XCTAssertTrue(announcer.announcements.contains { $0.contains("Recovery complete for External Drive") })
    }

    @MainActor
    func testActiveIndexingJobGuardBlocksRelink() async throws {
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: StubRecoveryBookmarkCodec())
        let panel = StubRecoveryOpenPanel()
        let announcer = RecordingRecoveryAnnouncer()
        let coordinator = GuidedRecoveryCoordinator(
            dependencies: GuidedRecoveryDependencies(
                bookmarkStore: store,
                openPanelPresenter: panel,
                announcer: announcer
            )
        )

        let runningReply = try decodeStatusReply(libraryID: "lib-busy", state: "RUNNING")
        let cancellingReply = try decodeStatusReply(libraryID: "lib-busy", state: "CANCELLING")
        let interruptedReply = try decodeStatusReply(libraryID: "lib-busy", state: "INTERRUPTED_UNCERTAIN")
        let idleReply = try decodeStatusReply(libraryID: "lib-busy", state: "IDLE")

        XCTAssertTrue(runningReply.isRelinkBlockedByIndexingJob)
        XCTAssertTrue(cancellingReply.isRelinkBlockedByIndexingJob)
        XCTAssertTrue(interruptedReply.isRelinkBlockedByIndexingJob)
        XCTAssertFalse(idleReply.isRelinkBlockedByIndexingJob)

        coordinator.reportVolumeOffline(
            OfflineVolumeReport(libraryID: "lib-busy", displayName: "Busy Library", reason: "Offline")
        )
        let relinked = await coordinator.relinkActiveItem(isRelinkBlocked: runningReply.isRelinkBlockedByIndexingJob)
        XCTAssertFalse(relinked)
        XCTAssertEqual(panel.callCount, 0)
        if case .failed(let message) = coordinator.state {
            XCTAssertTrue(message.contains("indexing job"))
        } else {
            XCTFail("Expected .failed state when relink is blocked by active indexing job")
        }
    }

    @MainActor
    func testLibraryIDBookmarkMigrationAndBookmarkStoreState() throws {
        let codec = StubRecoveryBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let folderURL = URL(fileURLWithPath: "/private/tmp/fixture_new_lib", isDirectory: true)
        let tempKey = folderURL.standardizedFileURL.path

        XCTAssertEqual(store.state(for: .personalLibrary("lib-assigned")), .notConfigured)
        _ = try store.saveBookmark(for: folderURL, slot: .personalLibrary(tempKey))
        XCTAssertEqual(store.allPersonalLibraryIDs(), [tempKey])

        let coordinator = GuidedRecoveryCoordinator(
            dependencies: GuidedRecoveryDependencies(
                bookmarkStore: store,
                openPanelPresenter: StubRecoveryOpenPanel(),
                announcer: RecordingRecoveryAnnouncer()
            )
        )
        _ = try coordinator.migratePersonalLibraryBookmark(
            PersonalLibraryBookmarkMigration(
                fromPath: tempKey,
                libraryID: "lib-assigned",
                url: folderURL
            )
        )

        XCTAssertEqual(store.allPersonalLibraryIDs(), ["lib-assigned"])
        XCTAssertEqual(store.state(for: .personalLibrary(tempKey)), .notConfigured)
        XCTAssertEqual(store.state(for: .personalLibrary("lib-assigned")), .authorized(path: tempKey))
        XCTAssertEqual(try store.resolveBookmark(for: .personalLibrary("lib-assigned")), folderURL)
    }

    @MainActor
    func testDiscoveryModelQueuesMultiSlotFailuresAndInvokesRelinkOnReauthorize() async throws {
        let codec = StubRecoveryBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let folderA = URL(fileURLWithPath: "/private/tmp/fixture_start_a", isDirectory: true)
        let folderB = URL(fileURLWithPath: "/private/tmp/fixture_start_b", isDirectory: true)
        let relocatedA = URL(fileURLWithPath: "/private/tmp/fixture_start_a_new", isDirectory: true)

        _ = try store.saveBookmark(for: folderA, slot: .personalLibrary("lib-a"))
        _ = try store.saveBookmark(for: folderB, slot: .personalLibrary("lib-b"))
        codec.failingPaths = [folderA.path, folderB.path]

        let panel = StubRecoveryOpenPanel()
        panel.queuedURLs = [relocatedA]
        let announcer = RecordingRecoveryAnnouncer()
        let child = StubRecoveryBridgeChild()
        child.enqueueResult(["status": "OK", "library_id": "lib-a"])
        child.enqueueResult([
            "status": "OK",
            "library_id": "lib-a",
            "state": "IDLE",
            "completed": 0,
            "total": 0,
            "coverage": "UNPUBLISHED",
            "availability": "AVAILABLE",
            "can_index": true,
        ])

        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/private/tmp/vip-recovery-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: store,
            openPanelPresenter: panel,
            recoveryAnnouncer: announcer
        )

        XCTAssertEqual(model.recoveryCoordinator.activeItem?.libraryID, "lib-a")
        XCTAssertEqual(model.recoveryCoordinator.pendingItems.map(\.libraryID), ["lib-b"])
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-a"))

        model.reauthorizeSlot(.personalLibrary("lib-a"))
        let deadline = Date().addingTimeInterval(2)
        while model.recoveryCoordinator.activeItem?.libraryID == "lib-a" && Date() < deadline {
            try? await Task.sleep(for: .milliseconds(10))
        }

        XCTAssertEqual(child.operations, ["library_relink", "library_status"])
        XCTAssertEqual(model.recoveryCoordinator.activeItem?.libraryID, "lib-b")
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-b"))
    }
}
