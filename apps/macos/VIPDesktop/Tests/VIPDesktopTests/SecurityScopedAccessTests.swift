import AVFoundation
import Foundation
import XCTest
@testable import VIPDesktop

private final class MockBookmarkCodec: SecurityScopedBookmarkCodec, @unchecked Sendable {
    private let lock = NSLock()
    var staleSlots: Set<String> = []
    var failingSlots: Set<String> = []
    var failRefreshSlots: Set<String> = []
    private(set) var createdURLs: [URL] = []
    private(set) var resolvedData: [Data] = []
    private var urlByToken: [String: URL] = [:]

    func createBookmarkData(for url: URL) throws -> Data {
        lock.lock(); defer { lock.unlock() }
        if failRefreshSlots.contains(url.path) {
            throw NSError(domain: NSCocoaErrorDomain, code: 256)
        }
        createdURLs.append(url)
        let token = "bm:\(url.path):\(createdURLs.count)"
        urlByToken[token] = url
        return Data(token.utf8)
    }

    func resolveBookmarkData(_ data: Data) throws -> SecurityScopedResolvedBookmark {
        lock.lock(); defer { lock.unlock() }
        resolvedData.append(data)
        let token = String(decoding: data, as: UTF8.self)
        guard let url = urlByToken[token] else {
            throw NSError(domain: NSCocoaErrorDomain, code: 259)
        }
        if failingSlots.contains(url.path) {
            throw NSError(domain: NSCocoaErrorDomain, code: 260)
        }
        if staleSlots.contains(url.path) {
            if failRefreshSlots.contains(url.path) {
                return SecurityScopedResolvedBookmark(url: url, wasStale: true, refreshedData: nil)
            }
            let newToken = "bm-refreshed:\(url.path)"
            urlByToken[newToken] = url
            return SecurityScopedResolvedBookmark(
                url: url,
                wasStale: true,
                refreshedData: Data(newToken.utf8)
            )
        }
        return SecurityScopedResolvedBookmark(url: url, wasStale: false, refreshedData: nil)
    }

    func registerExternalToken(_ token: String, for url: URL) {
        lock.lock(); defer { lock.unlock() }
        urlByToken[token] = url
    }
}

private final class MockResourceAccessor: SecurityScopedResourceAccessor, @unchecked Sendable {
    private let lock = NSLock()
    var deniedPaths: Set<String> = []
    private(set) var startCalls: [String] = []
    private(set) var stopCalls: [String] = []

    func startAccessing(_ url: URL) -> Bool {
        lock.lock(); defer { lock.unlock() }
        let path = url.standardizedFileURL.path
        startCalls.append(path)
        return !deniedPaths.contains(path)
    }

    func stopAccessing(_ url: URL) {
        lock.lock(); defer { lock.unlock() }
        stopCalls.append(url.standardizedFileURL.path)
    }
}

@MainActor
private final class MockOpenPanelPresenter: OpenPanelPresenting {
    var queuedResults: [URL?] = []
    private(set) var calls: [(title: String, canChooseFiles: Bool, canChooseDirectories: Bool)] = []

    func selectURL(
        title: String,
        prompt: String,
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL?,
        showsHiddenFiles: Bool
    ) -> URL? {
        calls.append((title, canChooseFiles, canChooseDirectories))
        return queuedResults.isEmpty ? nil : queuedResults.removeFirst()
    }
}

private final class StubSandboxBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var currentConfig: BridgeLaunchConfiguration?
    private var currentGen: UUID?
    private var queuedPayloads: [[String: Any]] = []
    private var recordedRequests: [[String: Any]] = []

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return running
    }

    func enqueueResponse(_ result: [String: Any], envelopeStatus: String = "OK") {
        lock.lock()
        queuedPayloads.append(["envelopeStatus": envelopeStatus, "result": result])
        lock.unlock()
    }

    func recordedRequestList() -> [[String: Any]] {
        lock.lock(); defer { lock.unlock() }
        return recordedRequests
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        if running, currentConfig == configuration, let currentGen { return currentGen }
        running = true; currentConfig = configuration; currentGen = generation
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let obj = try JSONSerialization.jsonObject(with: request) as? [String: Any] ?? [:]
        lock.lock(); recordedRequests.append(obj); lock.unlock()
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        let lastReq = recordedRequests.last
        let item = queuedPayloads.isEmpty ? nil : queuedPayloads.removeFirst()
        lock.unlock()
        let requestID = (lastReq?["request_id"] as? String) ?? "req-1"
        let envelope: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "status": (item?["envelopeStatus"] as? String) ?? "OK",
            "result": (item?["result"] as? [String: Any]) ?? ["status": "OK"],
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope)
        data.append(0x0a)
        return data
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); running = false; lock.unlock()
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); running = false; currentConfig = nil; currentGen = nil; lock.unlock()
        return true
    }
}

final class SecurityScopedAccessTests: XCTestCase {
    private func cleanupIsolatedSuite(_ suiteName: String) {
        UserDefaults.standard.removePersistentDomain(forName: suiteName)
        let plistURL = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Preferences", isDirectory: true)
            .appendingPathComponent("\(suiteName).plist")
        try? FileManager.default.removeItem(at: plistURL)
    }

    func testBookmarkStorePersistsAndRespectsEphemeralIsolation() throws {
        let codec = MockBookmarkCodec()
        let ephemeralStore = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-ws-ephemeral", isDirectory: true)

        let saved = try ephemeralStore.saveBookmark(for: wsURL, slot: .workspaceRoot)
        XCTAssertFalse(saved.isEmpty)
        XCTAssertEqual(ephemeralStore.state(for: .workspaceRoot), .authorized(path: wsURL.path))
        XCTAssertNil(UserDefaults.standard.data(forKey: SecurityScopedBookmarkSlot.workspaceRoot.defaultsKey))

        let resolved = try ephemeralStore.resolveBookmark(for: .workspaceRoot)
        XCTAssertEqual(resolved, wsURL)

        let suiteName = "org.centaurioun.vip.f12.bm.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let isolatedDefaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))
        let persistedStore = SecurityScopedBookmarkStore(defaults: isolatedDefaults, codec: codec)
        _ = try persistedStore.saveBookmark(for: wsURL, slot: .workspaceRoot)

        // Cold-restart store reads persisted bookmark from isolated suite, never .standard.
        let reloadedStore = SecurityScopedBookmarkStore(defaults: isolatedDefaults, codec: codec)
        XCTAssertEqual(try reloadedStore.resolveBookmark(for: .workspaceRoot), wsURL)
        XCTAssertNil(UserDefaults.standard.data(forKey: SecurityScopedBookmarkSlot.workspaceRoot.defaultsKey))
    }

    func testBookmarkStoreAtomicallyRefreshesStaleBookmarkAndFailsClosedOnRevocation() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.stale.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-ws-stale", isDirectory: true)
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let initialData = try store.saveBookmark(for: wsURL, slot: .workspaceRoot)

        // Simulate stale bookmark -> must refresh atomically in defaults.
        codec.staleSlots.insert(wsURL.path)
        let resolved = try store.resolveBookmark(for: .workspaceRoot)
        XCTAssertEqual(resolved, wsURL)
        let refreshedData = try XCTUnwrap(store.rawBookmarkData(for: .workspaceRoot))
        XCTAssertNotEqual(refreshedData, initialData)
        XCTAssertEqual(String(decoding: refreshedData, as: UTF8.self), "bm-refreshed:\(wsURL.path)")

        // Simulate revoked/moved target -> must clear bookmark, mark reauthorizationRequired, and throw.
        codec.failingSlots.insert(wsURL.path)
        XCTAssertThrowsError(try store.resolveBookmark(for: .workspaceRoot))
        XCTAssertNil(store.rawBookmarkData(for: .workspaceRoot))
        if case .reauthorizationRequired = store.state(for: .workspaceRoot) {
        } else {
            XCTFail("Expected .reauthorizationRequired state after failed resolution")
        }
    }

    func testAccessManagerReferenceCountsBalancedStartAndStop() {
        let accessor = MockResourceAccessor()
        let manager = SecurityScopedAccessManager(accessor: accessor)
        let url = URL(fileURLWithPath: "/private/tmp/f12-media-dir", isDirectory: true)

        let lease1 = manager.acquire(url: url)
        XCTAssertNotNil(lease1)
        XCTAssertEqual(accessor.startCalls, [url.path])
        XCTAssertEqual(manager.activeCount(for: url), 1)

        // Second concurrent acquire (e.g., Bridge + AVPlayer) must NOT call startAccessing twice.
        let lease2 = manager.acquire(url: url)
        XCTAssertNotNil(lease2)
        XCTAssertEqual(accessor.startCalls.count, 1)
        XCTAssertEqual(manager.activeCount(for: url), 2)

        // Releasing lease1 leaves count at 1 (no stopAccessing yet).
        lease1?.release()
        lease1?.release() // idempotent
        XCTAssertEqual(manager.activeCount(for: url), 1)
        XCTAssertTrue(accessor.stopCalls.isEmpty)

        // Releasing lease2 drops count to 0 -> balanced stopAccessing.
        lease2?.release()
        XCTAssertEqual(manager.activeCount(for: url), 0)
        XCTAssertEqual(accessor.stopCalls, [url.path])

        // Denied startAccessing fails closed and returns nil.
        accessor.deniedPaths.insert("/private/tmp/f12-denied")
        XCTAssertNil(manager.acquire(url: URL(fileURLWithPath: "/private/tmp/f12-denied", isDirectory: true)))
        XCTAssertEqual(manager.activeCount(for: URL(fileURLWithPath: "/private/tmp/f12-denied", isDirectory: true)), 0)
    }

    @MainActor
    func testDiscoveryModelOpenPanelBookmarkAndPlaybackLeaseLifecycle() async throws {
        let codec = MockBookmarkCodec()
        let accessor = MockResourceAccessor()
        let panel = MockOpenPanelPresenter()
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let accessManager = SecurityScopedAccessManager(accessor: accessor)

        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-chosen-ws", isDirectory: true)
        let sourceURL = URL(fileURLWithPath: "/private/tmp/f12-chosen-sources", isDirectory: true)
        panel.queuedResults = [wsURL, sourceURL]

        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: { _ in
                [
                    PlaybackSegmentMapping(
                        isEmpty: false,
                        source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
                        target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
                    )
                ]
            },
            workspacePreferenceDefaults: nil,
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )

        model.chooseWorkspaceFolder()
        XCTAssertEqual(model.startupSettings.workspaceRoot, wsURL.path)
        XCTAssertEqual(model.slotStates[.workspaceRoot], .authorized(path: wsURL.path))

        model.chooseSourceDirectory()
        XCTAssertEqual(model.slotStates[.sourceDirectory], .authorized(path: sourceURL.path))

        // Acquire playback lease for media under sourceURL, then stopBridge() must release all leases.
        let clipURL = sourceURL.appendingPathComponent("clip.mp4")
        let lease = model.acquirePlaybackLeaseForTesting(url: clipURL)
        XCTAssertNotNil(lease)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 1)
        model.stopBridge()
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        XCTAssertEqual(accessManager.totalActiveURLCount(), 0)
    }

    @MainActor
    func testAsyncAVPlayerPlaybackAcquiresAndReleasesBookmarkLeaseOnSwitchAndStop() async throws {
        let codec = MockBookmarkCodec()
        let accessor = MockResourceAccessor()
        let panel = MockOpenPanelPresenter()
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let accessManager = SecurityScopedAccessManager(accessor: accessor)

        let sourceURL = URL(fileURLWithPath: "/private/tmp/f12-async-sources", isDirectory: true)
        panel.queuedResults = [sourceURL]

        let child = StubSandboxBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/private/tmp/f12-ws"],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true },
            loadPlaybackTrackSegments: { _ in
                [
                    PlaybackSegmentMapping(
                        isEmpty: false,
                        source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
                        target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
                    )
                ]
            },
            workspacePreferenceDefaults: nil,
            bookmarkStore: bookmarkStore,
            accessManager: accessManager,
            openPanelPresenter: panel
        )

        model.chooseSourceDirectory()
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)

        let denseJSON = Data(#"{"candidate_ref":"dense-ref-1","rank":1,"score":0.9,"candidate_type":"POINT","evidence_class":"MATCHED","source_sample_pts":1000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#.utf8)
        model.selectedCandidate = try JSONDecoder().decode(BridgeCandidate.self, from: denseJSON)

        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "source_verification_state": "VERIFIED_AT_ADMISSION",
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "source_locator": sourceURL.appendingPathComponent("a.mp4").path,
        ])
        model.playPreview()
        let deadline = Date().addingTimeInterval(3)
        while model.isWorking && Date() < deadline {
            try? await Task.sleep(for: .milliseconds(10))
        }
        // Bridge + Playback hold 2 refs on sourceURL while active
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 2)
        XCTAssertNotNil(model.player)

        // Switching candidate/stopping bridge cleanly releases both playback & bridge leases
        model.stopBridge()
        XCTAssertNil(model.player)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        XCTAssertEqual(accessManager.totalActiveURLCount(), 0)
    }

    func testSandboxEntitlementsAreLeastPrivilegeAndOmitForbiddenKeys() throws {
        let entitlementsURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("Resources/VIPDesktop.entitlements")
        let data = try Data(contentsOf: entitlementsURL)
        let plist = try XCTUnwrap(
            PropertyListSerialization.propertyList(from: data, format: nil) as? [String: Any]
        )

        XCTAssertEqual(plist["com.apple.security.app-sandbox"] as? Bool, true)
        XCTAssertEqual(plist["com.apple.security.files.bookmarks.app-scope"] as? Bool, true)
        XCTAssertEqual(plist["com.apple.security.files.user-selected.read-write"] as? Bool, true)

        let forbiddenPrefixes = [
            "com.apple.security.network.",
            "com.apple.security.temporary-exception.",
            "com.apple.security.files.downloads.",
            "com.apple.security.files.movies.",
            "com.apple.security.files.pictures.",
            "com.apple.security.files.user-selected.read-only",
            "com.apple.security.cs.disable-library-validation",
        ]
        for key in plist.keys {
            for prefix in forbiddenPrefixes {
                XCTAssertFalse(key.hasPrefix(prefix), "Forbidden entitlement key present: \(key)")
            }
        }
    }

    func testValidatedLaunchTmpDirSupportsAppSandboxContainerTmpWithoutWeakeningShortTmp() throws {
        // Unsandboxed still enforces <= 64 bytes via validatedShortTmpDir
        XCTAssertNil(validatedShortTmpDir(from: ["TMPDIR": "/" + String(repeating: "a", count: 70)]))

        let containerRoot = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-f12-container-\(UUID().uuidString.prefix(8))/Data", isDirectory: true)
        let containerTmpDir = containerRoot.appendingPathComponent("tmp", isDirectory: true)
        try FileManager.default.createDirectory(at: containerTmpDir, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: containerRoot.deletingLastPathComponent()) }
        XCTAssertGreaterThan(containerTmpDir.path.utf8.count, 64)
        XCTAssertLessThanOrEqual(containerTmpDir.path.utf8.count, 90)

        let resolved = validatedLaunchTmpDir(
            from: ["TMPDIR": containerTmpDir.path + "/"],
            isSandboxed: true,
            homeDirectory: containerRoot.path
        )
        XCTAssertEqual(resolved, containerTmpDir.path)
        XCTAssertFalse(resolved?.hasSuffix("/") ?? true)

        // Reject out-of-container or unsandboxed >64-byte path
        XCTAssertNil(validatedLaunchTmpDir(
            from: ["TMPDIR": containerTmpDir.path],
            isSandboxed: false,
            homeDirectory: containerRoot.path
        ))
        XCTAssertNil(validatedLaunchTmpDir(
            from: ["TMPDIR": "/private/tmp"],
            isSandboxed: true,
            homeDirectory: containerRoot.path
        ).flatMap { $0 == "/private/tmp" ? nil : $0 }) // /private/tmp is <=64 so short-tmp allows it if writable, while >64 outside container fails:
        XCTAssertNil(validatedLaunchTmpDir(
            from: ["TMPDIR": "/private/tmp/" + String(repeating: "x", count: 60)],
            isSandboxed: true,
            homeDirectory: containerRoot.path
        ))
    }

    func testBookmarkStoreStateDistinguishesPersistedUnresolvedFromNotConfigured() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.state.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let initialStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertEqual(initialStore.state(for: .workspaceRoot), .notConfigured)

        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-persisted-ws", isDirectory: true)
        _ = try initialStore.saveBookmark(for: wsURL, slot: .workspaceRoot)
        XCTAssertEqual(initialStore.state(for: .workspaceRoot), .authorized(path: wsURL.path))

        // Cold-reloaded store has persisted bookmark bytes on disk before resolution.
        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertEqual(reloadedStore.state(for: .workspaceRoot), .persistedUnresolved)
        XCTAssertEqual(reloadedStore.state(for: .sourceDirectory), .notConfigured)

        // Resolving transitions persistedUnresolved -> authorized.
        XCTAssertEqual(try reloadedStore.resolveBookmark(for: .workspaceRoot), wsURL)
        XCTAssertEqual(reloadedStore.state(for: .workspaceRoot), .authorized(path: wsURL.path))

        // Removing transitions back to notConfigured.
        reloadedStore.removeBookmark(for: .workspaceRoot)
        XCTAssertEqual(reloadedStore.state(for: .workspaceRoot), .notConfigured)
    }

    @MainActor
    func testReauthorizationQueuePreservesFIFOOrderAndAdvancesOnDismissAndAuthorize() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.queue.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-q-ws", isDirectory: true)
        let libAURL = URL(fileURLWithPath: "/private/tmp/f12-q-lib-a", isDirectory: true)
        let libBURL = URL(fileURLWithPath: "/private/tmp/f12-q-lib-b", isDirectory: true)
        _ = try seedStore.saveBookmark(for: wsURL, slot: .workspaceRoot)
        _ = try seedStore.saveBookmark(for: libAURL, slot: .personalLibrary("lib-a"))
        _ = try seedStore.saveBookmark(for: libBURL, slot: .personalLibrary("lib-b"))

        // Simulate all three bookmarks failing resolution on cold launch.
        codec.failingSlots.insert(wsURL.path)
        codec.failingSlots.insert(libAURL.path)
        codec.failingSlots.insert(libBURL.path)

        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: reloadedStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )

        XCTAssertEqual(
            model.reauthorizationPromptQueue.map(\.slot),
            [.workspaceRoot, .personalLibrary("lib-a"), .personalLibrary("lib-b")]
        )
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .workspaceRoot)

        // Dismissing head advances to lib-a.
        model.dismissCurrentReauthorizationPrompt()
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-a"))

        // Authorizing lib-a advances to lib-b.
        let restoredAURL = URL(fileURLWithPath: "/private/tmp/f12-q-lib-a-restored", isDirectory: true)
        XCTAssertTrue(model.authorizePersonalLibraryURL(restoredAURL, libraryID: "lib-a"))
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-b"))

        // Dismissing final item empties the queue.
        model.dismissCurrentReauthorizationPrompt()
        XCTAssertNil(model.reauthorizationPrompt)
        XCTAssertTrue(model.reauthorizationPromptQueue.isEmpty)
    }

    @MainActor
    func testPersonalLibraryReauthorizationInvokesLibraryRelinkRefreshesStatusAndAdvancesQueue() async throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.relink.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let oldURL1 = URL(fileURLWithPath: "/private/tmp/f12-moved-lib-1", isDirectory: true)
        let oldURL2 = URL(fileURLWithPath: "/private/tmp/f12-moved-lib-2", isDirectory: true)
        _ = try seedStore.saveBookmark(for: oldURL1, slot: .personalLibrary("lib-1"))
        _ = try seedStore.saveBookmark(for: oldURL2, slot: .personalLibrary("lib-2"))
        codec.failingSlots.insert(oldURL1.path)
        codec.failingSlots.insert(oldURL2.path)

        let child = StubSandboxBridgeChild()
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
        ])
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
            "state": "IDLE",
            "completed": 0,
            "total": 0,
            "coverage": "UNPUBLISHED",
            "availability": "AVAILABLE",
            "can_index": true,
        ])

        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/private/tmp/f12-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: reloadedStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )

        XCTAssertEqual(
            model.reauthorizationPromptQueue.map(\.slot),
            [.personalLibrary("lib-1"), .personalLibrary("lib-2")]
        )

        let relinkedURL = URL(fileURLWithPath: "/private/tmp/f12-restored-lib-1", isDirectory: true)
        var refreshedAvailability: String?
        let ok = await model.reauthorizePersonalLibrary("lib-1", url: relinkedURL) { refreshed in
            refreshedAvailability = refreshed?.availability
        }

        XCTAssertTrue(ok)
        XCTAssertEqual(refreshedAvailability, "AVAILABLE")
        XCTAssertEqual(
            reloadedStore.state(for: .personalLibrary("lib-1")),
            .authorized(path: relinkedURL.standardizedFileURL.path)
        )
        // Queue advanced to lib-2.
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-2"))

        let requests = child.recordedRequestList()
        XCTAssertEqual(requests.count, 2)
        XCTAssertEqual(requests[0]["operation"] as? String, "library_relink")
        let relinkArgs = requests[0]["arguments"] as? [String: Any]
        XCTAssertEqual(relinkArgs?["library_id"] as? String, "lib-1")
        XCTAssertEqual(relinkArgs?["path"] as? String, relinkedURL.path)
        XCTAssertEqual(requests[1]["operation"] as? String, "library_status")
        let statusArgs = requests[1]["arguments"] as? [String: Any]
        XCTAssertEqual(statusArgs?["library_id"] as? String, "lib-1")
    }

    @MainActor
    func testRekeyPersonalLibraryBookmarkMovesFromPathKeyToLibraryID() {
        let codec = MockBookmarkCodec()
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: bookmarkStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )

        let folderURL = URL(fileURLWithPath: "/private/tmp/f12-new-library", isDirectory: true)
        let tempKey = folderURL.standardizedFileURL.path
        XCTAssertTrue(model.authorizePersonalLibraryURL(folderURL, libraryID: nil))
        XCTAssertNotNil(bookmarkStore.rawBookmarkData(for: .personalLibrary(tempKey)))
        XCTAssertTrue(bookmarkStore.allPersonalLibraryIDs().isEmpty)

        model.rekeyPersonalLibraryBookmark(for: folderURL, to: "lib-server-42")

        XCTAssertEqual(bookmarkStore.allPersonalLibraryIDs(), ["lib-server-42"])
        XCTAssertNil(bookmarkStore.rawBookmarkData(for: .personalLibrary(tempKey)))
        XCTAssertEqual(bookmarkStore.state(for: .personalLibrary(tempKey)), .notConfigured)
        XCTAssertEqual(
            bookmarkStore.state(for: .personalLibrary("lib-server-42")),
            .authorized(path: tempKey)
        )
    }

    @MainActor
    func testFailedCreatedLibraryBookmarkTransferReleasesPathAndRelaunchPromptsOnlyForID() throws {
        let suite = "org.centaurioun.vip.transfer.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suite) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let manager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"], bookmarkStore: store,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        let url = URL(fileURLWithPath: "/tmp/f12-new-library", isDirectory: true)
        let temp = SecurityScopedBookmarkSlot.personalLibrary(url.standardizedFileURL.path)
        let library = SecurityScopedBookmarkSlot.personalLibrary("lib-created")
        XCTAssertTrue(model.authorizePersonalLibraryURL(url, libraryID: nil))
        XCTAssertEqual(manager.activeCount(for: url), 1)
        XCTAssertNil(defaults.data(forKey: temp.defaultsKey))
        XCTAssertTrue(SecurityScopedBookmarkStore(defaults: defaults, codec: codec).allPersonalLibraryIDs().isEmpty)

        codec.failRefreshSlots.insert(url.path)
        model.rekeyPersonalLibraryBookmark(for: url, to: "lib-created")
        XCTAssertEqual(store.allPersonalLibraryIDs(), ["lib-created"])
        XCTAssertNil(store.rawBookmarkData(for: temp))
        XCTAssertEqual(store.state(for: temp), .notConfigured)
        XCTAssertFalse(model.authorizedBookmarkURLs().contains(url))
        XCTAssertEqual(manager.activeCount(for: url), 0)
        XCTAssertEqual(model.reauthorizationPromptQueue.map(\.slot), [library])

        let restored = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let relaunched = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"], bookmarkStore: restored,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertEqual(restored.allPersonalLibraryIDs(), ["lib-created"])
        XCTAssertEqual(relaunched.reauthorizationPromptQueue.map(\.slot), [library])
        XCTAssertTrue(relaunched.authorizedBookmarkURLs().isEmpty)
        XCTAssertEqual(manager.activeCount(for: url), 0)
    }

    @MainActor
    func testLegacyPathBookmarkIsDiscardedWithoutAccessAndInvalidTransferDropsLease() throws {
        let suite = "org.centaurioun.vip.legacy.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suite) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        let codec = MockBookmarkCodec()
        let url = URL(fileURLWithPath: "/tmp/f12-path-legacy", isDirectory: true)
        let key = url.standardizedFileURL.path
        let temp = SecurityScopedBookmarkSlot.personalLibrary(key)
        defaults.set(try codec.createBookmarkData(for: url), forKey: temp.defaultsKey)
        defaults.set([key], forKey: "vip.desktop.security-bookmarks.v1.personalLibraryIndex")
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let manager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"], bookmarkStore: store,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertTrue(store.allPersonalLibraryIDs().isEmpty)
        XCTAssertNil(defaults.data(forKey: temp.defaultsKey))
        XCTAssertTrue(model.authorizedBookmarkURLs().isEmpty)
        XCTAssertTrue(model.reauthorizationPromptQueue.isEmpty)
        for invalid in ["  ", key] {
            XCTAssertTrue(model.authorizePersonalLibraryURL(url, libraryID: nil))
            XCTAssertEqual(manager.activeCount(for: url), 1)
            model.rekeyPersonalLibraryBookmark(for: url, to: invalid)
            XCTAssertEqual(manager.activeCount(for: url), 0)
            XCTAssertTrue(store.allPersonalLibraryIDs().isEmpty)
            XCTAssertTrue(model.reauthorizationPromptQueue.isEmpty)
        }
    }

    @MainActor
    func testFailedInitialBookmarkSaveCannotPersistPathAsRecoveryID() throws {
        let suite = "org.centaurioun.vip.initial.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suite) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let manager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"], bookmarkStore: store,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        let url = URL(fileURLWithPath: "/tmp/f12-create-failure", isDirectory: true)
        let temp = SecurityScopedBookmarkSlot.personalLibrary(url.standardizedFileURL.path)
        codec.failRefreshSlots.insert(url.path)
        XCTAssertFalse(model.authorizePersonalLibraryURL(url, libraryID: nil))
        XCTAssertTrue(store.allPersonalLibraryIDs().isEmpty)
        XCTAssertNil(defaults.string(forKey: temp.reauthorizationReasonDefaultsKey))
        XCTAssertEqual(manager.activeCount(for: url), 0)
        model.rekeyPersonalLibraryBookmark(for: url, to: "lib-created")
        let restored = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let relaunched = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"], bookmarkStore: restored,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertEqual(restored.allPersonalLibraryIDs(), ["lib-created"])
        XCTAssertEqual(relaunched.reauthorizationPromptQueue.map(\.slot), [.personalLibrary("lib-created")])
        XCTAssertNil(defaults.string(forKey: temp.reauthorizationReasonDefaultsKey))
    }

    @MainActor
    func testPersonalLibraryReauthorizationPreservesPriorBindingOnRefusedRelinkAndRetriesSuccessfully() async throws {
        let codec = MockBookmarkCodec()
        let accessor = MockResourceAccessor()
        let suiteName = "org.centaurioun.vip.f12.relink.refused.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let priorURL = URL(fileURLWithPath: "/private/tmp/f12-prior-lib-1", isDirectory: true)
        let priorData = try seedStore.saveBookmark(for: priorURL, slot: .personalLibrary("lib-1"))

        let child = StubSandboxBridgeChild()
        // 1st attempt: bridge refuses relink for wrong folder.
        child.enqueueResponse(
            ["status": "ERROR", "error_code": "RELINK_REFUSED"],
            envelopeStatus: "ERROR"
        )
        // 2nd attempt (retry): bridge accepts relink and returns valid status.
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
        ])
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
            "state": "IDLE",
            "completed": 0,
            "total": 0,
            "coverage": "UNPUBLISHED",
            "availability": "AVAILABLE",
            "can_index": true,
        ])

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/private/tmp/f12-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: store,
            accessManager: accessManager,
            openPanelPresenter: MockOpenPanelPresenter()
        )

        // Prior binding is active; enqueue lib-1 ahead of lib-2 in FIFO queue.
        XCTAssertEqual(model.slotStates[.personalLibrary("lib-1")], .authorized(path: priorURL.standardizedFileURL.path))
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(priorURL))
        model.enqueueReauthorizationPrompt(slot: .personalLibrary("lib-1"), message: "Folder moved.")
        model.enqueueReauthorizationPrompt(slot: .personalLibrary("lib-2"), message: "Second library.")

        let refusedURL = URL(fileURLWithPath: "/private/tmp/f12-wrong-folder", isDirectory: true)
        var relinkCallbackCount = 0
        let firstAttemptOK = await model.reauthorizePersonalLibrary("lib-1", url: refusedURL) { _ in
            relinkCallbackCount += 1
        }

        XCTAssertFalse(firstAttemptOK)
        XCTAssertEqual(relinkCallbackCount, 0)
        // Prior durable and in-memory bindings must remain intact.
        XCTAssertEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(store.state(for: .personalLibrary("lib-1")), .authorized(path: priorURL.standardizedFileURL.path))
        XCTAssertEqual(model.slotStates[.personalLibrary("lib-1")], .authorized(path: priorURL.standardizedFileURL.path))
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(priorURL))
        XCTAssertFalse(model.authorizedBookmarkURLs().contains(refusedURL))
        XCTAssertEqual(accessManager.activeCount(for: refusedURL), 0)
        // Prompt remains at head of FIFO queue with failure message and is retryable.
        XCTAssertEqual(model.reauthorizationPromptQueue.map(\.slot), [.personalLibrary("lib-1"), .personalLibrary("lib-2")])
        XCTAssertTrue(model.reauthorizationPrompt?.message.contains("RELINK_REFUSED") == true)
        XCTAssertFalse(model.isReauthorizing)

        // Retry with the valid replacement folder succeeds, commits binding, refreshes status, and advances FIFO queue.
        let retryURL = URL(fileURLWithPath: "/private/tmp/f12-valid-lib-1", isDirectory: true)
        var refreshedAvailability: String?
        let retryOK = await model.reauthorizePersonalLibrary("lib-1", url: retryURL) { refreshed in
            relinkCallbackCount += 1
            refreshedAvailability = refreshed?.availability
        }

        XCTAssertTrue(retryOK)
        XCTAssertEqual(relinkCallbackCount, 1)
        XCTAssertEqual(refreshedAvailability, "AVAILABLE")
        XCTAssertNotEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(store.state(for: .personalLibrary("lib-1")), .authorized(path: retryURL.standardizedFileURL.path))
        XCTAssertEqual(model.slotStates[.personalLibrary("lib-1")], .authorized(path: retryURL.standardizedFileURL.path))
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(retryURL))
        XCTAssertFalse(model.authorizedBookmarkURLs().contains(priorURL))
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-2"))

        let requests = child.recordedRequestList()
        XCTAssertEqual(requests.count, 3)
        XCTAssertEqual(requests[0]["operation"] as? String, "library_relink")
        XCTAssertEqual((requests[0]["arguments"] as? [String: Any])?["path"] as? String, refusedURL.path)
        XCTAssertEqual(requests[1]["operation"] as? String, "library_relink")
        XCTAssertEqual((requests[1]["arguments"] as? [String: Any])?["path"] as? String, retryURL.path)
        XCTAssertEqual(requests[2]["operation"] as? String, "library_status")
    }

    @MainActor
    func testPersonalLibraryReauthorizationDistinguishesPostRelinkStatusRefreshFailure() async throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.relink.statusfail.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let priorURL = URL(fileURLWithPath: "/private/tmp/f12-prior-statusfail-lib-1", isDirectory: true)
        let priorData = try seedStore.saveBookmark(for: priorURL, slot: .personalLibrary("lib-1"))

        let child = StubSandboxBridgeChild()
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
        ])
        child.enqueueResponse(
            ["status": "ERROR", "error_code": "STATUS_UNAVAILABLE"],
            envelopeStatus: "ERROR"
        )

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/private/tmp/f12-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: store,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        model.enqueueReauthorizationPrompt(slot: .personalLibrary("lib-1"), message: "Folder moved.")
        model.enqueueReauthorizationPrompt(slot: .personalLibrary("lib-2"), message: "Second library.")

        let replacementURL = URL(fileURLWithPath: "/private/tmp/f12-new-statusfail-lib-1", isDirectory: true)
        var relinkCallbackInvoked = false
        var receivedRefreshedStatus: ManagedLibraryReply?
        let ok = await model.reauthorizePersonalLibrary("lib-1", url: replacementURL) { refreshed in
            relinkCallbackInvoked = true
            receivedRefreshedStatus = refreshed
        }

        // Relink succeeded so the replacement binding is committed, onRelinked runs with nil status,
        // and FIFO queue advances while status clearly reports the post-relink status-refresh failure.
        XCTAssertTrue(ok)
        XCTAssertTrue(relinkCallbackInvoked)
        XCTAssertNil(receivedRefreshedStatus)
        XCTAssertNotEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(store.state(for: .personalLibrary("lib-1")), .authorized(path: replacementURL.standardizedFileURL.path))
        XCTAssertEqual(model.slotStates[.personalLibrary("lib-1")], .authorized(path: replacementURL.standardizedFileURL.path))
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(replacementURL))
        XCTAssertEqual(model.reauthorizationPrompt?.slot, .personalLibrary("lib-2"))
        XCTAssertTrue(model.status.contains("relinked"))
        XCTAssertTrue(model.status.contains("status refresh failed"))
        XCTAssertTrue(model.status.contains("STATUS_UNAVAILABLE"))
    }

    @MainActor
    func testChoosePythonRuntimeValidatesBeforeSavingBookmarkAndAcceptsSymlinkedVenv() throws {
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-choose-python-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let emptyDir = root.appendingPathComponent("empty", isDirectory: true)
        let validVenv = root.appendingPathComponent("venv", isDirectory: true)
        let outside = root.appendingPathComponent("base", isDirectory: true)
        let brokenVenv = root.appendingPathComponent("broken-venv", isDirectory: true)
        try FileManager.default.createDirectory(at: emptyDir, withIntermediateDirectories: true)
        try FileManager.default.createDirectory(at: validVenv.appendingPathComponent("bin"), withIntermediateDirectories: true)
        try FileManager.default.createDirectory(at: outside, withIntermediateDirectories: true)
        try FileManager.default.createDirectory(at: brokenVenv.appendingPathComponent("bin"), withIntermediateDirectories: true)

        let basePython = outside.appendingPathComponent("python3.12")
        try Data("#!/bin/sh\nexit 0\n".utf8).write(to: basePython)
        try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: basePython.path)
        try Data("home = \(outside.path)\n".utf8).write(to: validVenv.appendingPathComponent("pyvenv.cfg"))
        try FileManager.default.createSymbolicLink(
            at: validVenv.appendingPathComponent("bin/python3"),
            withDestinationURL: basePython
        )
        try Data("home = /nonexistent\n".utf8).write(to: brokenVenv.appendingPathComponent("pyvenv.cfg"))
        try FileManager.default.createSymbolicLink(
            at: brokenVenv.appendingPathComponent("bin/python3"),
            withDestinationURL: outside.appendingPathComponent("missing-python")
        )

        let codec = MockBookmarkCodec()
        let bookmarkStore = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let openPanel = MockOpenPanelPresenter()
        let model = DiscoveryModel(bookmarkStore: bookmarkStore, openPanelPresenter: openPanel)

        // Invalid empty folder is rejected before saving bookmark or pythonPath.
        openPanel.queuedResults = [emptyDir]
        model.choosePythonRuntime()
        XCTAssertTrue(model.pythonPath.isEmpty)
        XCTAssertNil(bookmarkStore.rawBookmarkData(for: .pythonRuntime))
        XCTAssertTrue(codec.createdURLs.isEmpty)
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("invalid"))

        // Valid symlinked virtual environment is accepted and bookmarked.
        openPanel.queuedResults = [validVenv]
        model.choosePythonRuntime()
        XCTAssertEqual(model.pythonPath, validVenv.path)
        XCTAssertNotNil(bookmarkStore.rawBookmarkData(for: .pythonRuntime))
        XCTAssertEqual(codec.createdURLs, [validVenv])

        // Subsequent invalid broken-symlink venv leaves existing valid pythonPath and bookmark intact.
        openPanel.queuedResults = [brokenVenv]
        model.choosePythonRuntime()
        XCTAssertEqual(model.pythonPath, validVenv.path)
        XCTAssertEqual(codec.createdURLs, [validVenv])
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("invalid"))
    }

    func testFailedResolutionPersistsReauthorizationStateAcrossStoreInstances() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.reauth.persist.fail.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-persist-ws", isDirectory: true)
        _ = try store.saveBookmark(for: wsURL, slot: .workspaceRoot)

        codec.failingSlots.insert(wsURL.path)
        XCTAssertThrowsError(try store.resolveBookmark(for: .workspaceRoot))
        XCTAssertNil(store.rawBookmarkData(for: .workspaceRoot))

        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertEqual(reloadedStore.state(for: .workspaceRoot), store.state(for: .workspaceRoot))
        XCTAssertNotNil(defaults.string(forKey: SecurityScopedBookmarkSlot.workspaceRoot.reauthorizationReasonDefaultsKey))
    }

    func testMarkReauthorizationRequiredPersistsAcrossStoreInstances() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.reauth.persist.mark.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let libSlot = SecurityScopedBookmarkSlot.personalLibrary("lib-persist")
        store.markReauthorizationRequired(for: .sourceDirectory, reason: "Source folder revoked.")
        store.markReauthorizationRequired(for: libSlot, reason: "Personal library moved.")

        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertEqual(reloadedStore.state(for: .sourceDirectory), .reauthorizationRequired(reason: "Source folder revoked."))
        XCTAssertEqual(reloadedStore.state(for: libSlot), .reauthorizationRequired(reason: "Personal library moved."))
        XCTAssertTrue(reloadedStore.allPersonalLibraryIDs().contains("lib-persist"))
    }

    func testRemoveBookmarkClearsPersistedReauthorizationState() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.reauth.persist.remove.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let libSlot = SecurityScopedBookmarkSlot.personalLibrary("lib-persist")
        store.markReauthorizationRequired(for: .sourceDirectory, reason: "Source folder revoked.")
        store.markReauthorizationRequired(for: libSlot, reason: "Personal library moved.")

        let reloadedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        reloadedStore.removeBookmark(for: .sourceDirectory)
        reloadedStore.removeBookmark(for: libSlot)

        let postCleanupStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertEqual(postCleanupStore.state(for: .sourceDirectory), .notConfigured)
        XCTAssertEqual(postCleanupStore.state(for: libSlot), .notConfigured)
        XCTAssertFalse(postCleanupStore.allPersonalLibraryIDs().contains("lib-persist"))
    }

    func testCommitStagedBookmarkDataClearsPersistedReauthorizationState() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.reauth.persist.commit.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        store.markReauthorizationRequired(for: .workspaceRoot, reason: "Workspace moved.")

        let replacementWS = URL(fileURLWithPath: "/private/tmp/f12-persist-ws-new", isDirectory: true)
        let stagedData = try store.createStagedBookmarkData(for: replacementWS)
        store.commitStagedBookmarkData(stagedData, for: replacementWS, slot: .workspaceRoot)

        let postCommitStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertNil(defaults.string(forKey: SecurityScopedBookmarkSlot.workspaceRoot.reauthorizationReasonDefaultsKey))
        XCTAssertEqual(postCommitStore.state(for: .workspaceRoot), .persistedUnresolved)
    }

    @MainActor
    func testRestoreReenqueuesPromptsAcrossRelaunchesForStartupAndPersonalLibrarySlots() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.reauth.relaunch.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let wsURL = URL(fileURLWithPath: "/private/tmp/f12-relaunch-ws", isDirectory: true)
        let libURL = URL(fileURLWithPath: "/private/tmp/f12-relaunch-lib", isDirectory: true)
        _ = try seedStore.saveBookmark(for: wsURL, slot: .workspaceRoot)
        _ = try seedStore.saveBookmark(for: libURL, slot: .personalLibrary("lib-relaunch"))

        // Launch 1: both bookmarks fail resolution; user dismisses prompts and quits.
        codec.failingSlots.insert(wsURL.path)
        codec.failingSlots.insert(libURL.path)
        let firstLaunchModel = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: SecurityScopedBookmarkStore(defaults: defaults, codec: codec),
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertEqual(
            firstLaunchModel.reauthorizationPromptQueue.map(\.slot),
            [.workspaceRoot, .personalLibrary("lib-relaunch")]
        )
        firstLaunchModel.dismissCurrentReauthorizationPrompt()
        firstLaunchModel.dismissCurrentReauthorizationPrompt()
        XCTAssertTrue(firstLaunchModel.reauthorizationPromptQueue.isEmpty)

        // Launch 2: bookmark bytes are gone, but persisted reauthorization records re-enqueue both prompts.
        let relaunchedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        XCTAssertNil(relaunchedStore.rawBookmarkData(for: .workspaceRoot))
        XCTAssertNil(relaunchedStore.rawBookmarkData(for: .personalLibrary("lib-relaunch")))
        let relaunchedModel = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: relaunchedStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertEqual(
            relaunchedModel.reauthorizationPromptQueue.map(\.slot),
            [.workspaceRoot, .personalLibrary("lib-relaunch")]
        )
        assertReauthorizationRequired(
            relaunchedModel.slotStates[.workspaceRoot],
            "Expected startup slot to remain .reauthorizationRequired across relaunch"
        )
        assertReauthorizationRequired(
            relaunchedModel.slotStates[.personalLibrary("lib-relaunch")],
            "Expected personal library slot to remain .reauthorizationRequired across relaunch"
        )

        // Calling restorePersonalLibraryBookmarks again (e.g. view onAppear) does not duplicate prompts.
        relaunchedModel.restorePersonalLibraryBookmarks()
        XCTAssertEqual(
            relaunchedModel.reauthorizationPromptQueue.map(\.slot),
            [.workspaceRoot, .personalLibrary("lib-relaunch")]
        )
    }

    private func assertReauthorizationRequired(
        _ state: SecurityScopedSlotState?,
        _ message: String,
        file: StaticString = #filePath,
        line: UInt = #line
    ) {
        guard case .reauthorizationRequired = state else {
            XCTFail(message, file: file, line: line)
            return
        }
    }

    @MainActor
    func testRelaunchRequeuesMissingIndexedPersonalLibraryAndSkipsRemovedLibrary() throws {
        let codec = MockBookmarkCodec()
        let suiteName = "org.centaurioun.vip.f12.relaunch.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))

        let seedStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let expiredURL = URL(fileURLWithPath: "/private/tmp/f12-relaunch-expired", isDirectory: true)
        let healthyURL = URL(fileURLWithPath: "/private/tmp/f12-relaunch-healthy", isDirectory: true)
        _ = try seedStore.saveBookmark(for: expiredURL, slot: .personalLibrary("lib-expired"))
        _ = try seedStore.saveBookmark(for: healthyURL, slot: .personalLibrary("lib-healthy"))
        codec.failingSlots.insert(expiredURL.path)

        // First launch fails resolution and clears bookmark payload while retaining ID in personalLibraryIndex.
        let firstLaunchStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        _ = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: firstLaunchStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertNil(firstLaunchStore.rawBookmarkData(for: .personalLibrary("lib-expired")))
        XCTAssertEqual(firstLaunchStore.allPersonalLibraryIDs(), ["lib-expired", "lib-healthy"])

        // Older releases retained the library ID without a stored reauthorization reason.
        defaults.removeObject(forKey: SecurityScopedBookmarkSlot.personalLibrary("lib-expired").reauthorizationReasonDefaultsKey)
        let relaunchStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let relaunchModel = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: relaunchStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertEqual(relaunchModel.reauthorizationPromptQueue.map(\.slot), [.personalLibrary("lib-expired")])
        assertReauthorizationRequired(
            relaunchModel.slotStates[.personalLibrary("lib-expired")],
            "Expected reauthorization for the indexed library with no bookmark payload"
        )
        XCTAssertEqual(
            relaunchModel.slotStates[.personalLibrary("lib-healthy")],
            .authorized(path: healthyURL.standardizedFileURL.path)
        )

        // Removing the bookmark unregisters the ID from personalLibraryIndex so future launches do not re-prompt.
        relaunchStore.removeBookmark(for: .personalLibrary("lib-expired"))
        XCTAssertEqual(relaunchStore.allPersonalLibraryIDs(), ["lib-healthy"])

        let afterRemovalStore = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let afterRemovalModel = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            workspacePreferenceDefaults: nil,
            bookmarkStore: afterRemovalStore,
            accessManager: SecurityScopedAccessManager(accessor: MockResourceAccessor()),
            openPanelPresenter: MockOpenPanelPresenter()
        )
        XCTAssertTrue(afterRemovalModel.reauthorizationPromptQueue.isEmpty)
        XCTAssertEqual(
            afterRemovalModel.slotStates[.personalLibrary("lib-healthy")],
            .authorized(path: healthyURL.standardizedFileURL.path)
        )
    }

    @MainActor
    func testRevokedLiveBookmarkDropsResolvedURLAndBridgeAccess() throws {
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let manager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences"],
            bookmarkStore: store, accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        let url = URL(fileURLWithPath: "/tmp/f12-revoke-live", isDirectory: true)
        XCTAssertTrue(model.authorizePersonalLibraryURL(url, libraryID: "revoked"))
        XCTAssertEqual(manager.activeCount(for: url), 1)
        codec.failingSlots.insert(url.path)
        model.restorePersonalLibraryBookmarks()
        XCTAssertNil(store.rawBookmarkData(for: .personalLibrary("revoked")))
        XCTAssertFalse(model.authorizedBookmarkURLs().contains(url))
        XCTAssertEqual(manager.activeCount(for: url), 0)
        XCTAssertEqual(model.reauthorizationPromptQueue.map(\.slot), [.personalLibrary("revoked")])
    }

    @MainActor
    func testRelinkRejectsReplyForAnotherLibraryBeforeCommit() async throws {
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: nil, codec: codec)
        let manager = SecurityScopedAccessManager(accessor: MockResourceAccessor())
        let child = StubSandboxBridgeChild()
        child.enqueueResponse(["status": "OK", "library_id": "lib-other"])
        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/tmp/f12-ws"],
            bridge: PythonBridge(controller: child), bookmarkStore: store,
            accessManager: manager, openPanelPresenter: MockOpenPanelPresenter()
        )
        let url = URL(fileURLWithPath: "/tmp/f12-relink-live", isDirectory: true)
        let previous = URL(fileURLWithPath: "/tmp/f12-prior-live", isDirectory: true)
        XCTAssertTrue(model.authorizePersonalLibraryURL(previous, libraryID: "lib-1"))
        let priorData = try XCTUnwrap(store.rawBookmarkData(for: .personalLibrary("lib-1")))
        let ok = await model.reauthorizePersonalLibrary("lib-1", url: url)
        XCTAssertFalse(ok)
        XCTAssertEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(manager.activeCount(for: url), 0)
        XCTAssertEqual(manager.activeCount(for: previous), 1)
        XCTAssertEqual(child.recordedRequestList().count, 1)
    }

    @MainActor
    func testManualRelinkFailurePreservesPriorBookmarkDataAndResolvedURL() async throws {
        let suiteName = "org.centaurioun.vip.manual.relink.fail.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())

        let priorURL = URL(fileURLWithPath: "/tmp/vip-manual-relink-prior", isDirectory: true)
        let priorData = try store.saveBookmark(for: priorURL, slot: .personalLibrary("lib-1"))

        let child = StubSandboxBridgeChild()
        child.enqueueResponse(
            ["status": "ERROR", "error_code": "RELINK_REFUSED"],
            envelopeStatus: "ERROR"
        )

        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/tmp/vip-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: store,
            accessManager: accessManager,
            openPanelPresenter: MockOpenPanelPresenter()
        )
        let libraryModel = PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1"
        )
        libraryModel.playbackPermissionDenied = true

        let invalidURL = URL(fileURLWithPath: "/tmp/vip-manual-relink-invalid", isDirectory: true)
        let ok = await libraryModel.relinkSelectedLibrary(to: invalidURL, using: model)

        XCTAssertFalse(ok)
        XCTAssertEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(
            store.state(for: .personalLibrary("lib-1")),
            .authorized(path: priorURL.standardizedFileURL.path)
        )
        XCTAssertEqual(
            model.slotStates[.personalLibrary("lib-1")],
            .authorized(path: priorURL.standardizedFileURL.path)
        )
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(priorURL))
        XCTAssertFalse(model.authorizedBookmarkURLs().contains(invalidURL))
        XCTAssertEqual(accessManager.activeCount(for: invalidURL), 0)
        XCTAssertTrue(model.reauthorizationPromptQueue.isEmpty)
        XCTAssertTrue(libraryModel.message.contains("RELINK_REFUSED"))
        XCTAssertTrue(libraryModel.playbackPermissionDenied)
        XCTAssertFalse(libraryModel.busy)
    }

    @MainActor
    func testManualRelinkClearsPlaybackPermissionDeniedEvenWhenStatusRefreshThrows() async throws {
        let suiteName = "org.centaurioun.vip.manual.relink.statusfail.\(UUID().uuidString)"
        defer { cleanupIsolatedSuite(suiteName) }
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suiteName))
        let codec = MockBookmarkCodec()
        let store = SecurityScopedBookmarkStore(defaults: defaults, codec: codec)
        let accessManager = SecurityScopedAccessManager(accessor: MockResourceAccessor())

        let priorURL = URL(fileURLWithPath: "/tmp/vip-statusfail-prior", isDirectory: true)
        let priorData = try store.saveBookmark(for: priorURL, slot: .personalLibrary("lib-1"))

        let child = StubSandboxBridgeChild()
        child.enqueueResponse([
            "status": "OK",
            "library_id": "lib-1",
        ])
        child.enqueueResponse(
            ["status": "ERROR", "error_code": "STATUS_UNAVAILABLE"],
            envelopeStatus: "ERROR"
        )

        let model = DiscoveryModel(
            launcherArguments: ["--ephemeral-preferences", "--workspace-root", "/tmp/vip-ws"],
            bridge: PythonBridge(controller: child),
            workspacePreferenceDefaults: nil,
            bookmarkStore: store,
            accessManager: accessManager,
            openPanelPresenter: MockOpenPanelPresenter()
        )
        let libraryModel = PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1"
        )
        libraryModel.playbackPermissionDenied = true

        let replacementURL = URL(fileURLWithPath: "/tmp/vip-statusfail-replacement", isDirectory: true)
        let ok = await libraryModel.relinkSelectedLibrary(to: replacementURL, using: model)

        XCTAssertTrue(ok)
        XCTAssertFalse(libraryModel.playbackPermissionDenied)
        XCTAssertNotEqual(store.rawBookmarkData(for: .personalLibrary("lib-1")), priorData)
        XCTAssertEqual(
            model.slotStates[.personalLibrary("lib-1")],
            .authorized(path: replacementURL.standardizedFileURL.path)
        )
        XCTAssertTrue(model.authorizedBookmarkURLs().contains(replacementURL))
        XCTAssertTrue(libraryModel.message.contains("status refresh failed"))
        XCTAssertTrue(libraryModel.message.contains("STATUS_UNAVAILABLE"))
        XCTAssertFalse(libraryModel.busy)
    }
}
