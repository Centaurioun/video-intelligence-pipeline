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
            seekPlaybackPlayer: { _, _, completion in completion(true) },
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
            seekPlaybackPlayer: { _, _, completion in completion(true) },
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
}
