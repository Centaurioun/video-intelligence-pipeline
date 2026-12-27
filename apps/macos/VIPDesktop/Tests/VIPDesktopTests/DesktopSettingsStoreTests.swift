import XCTest
@testable import VIPDesktop

final class DesktopSettingsStoreTests: XCTestCase {
    func testClearPreservesUnexpectedDirectory() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: directory) }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let marker = directory.appendingPathComponent("preserve")
        try Data().write(to: marker)
        XCTAssertThrowsError(try DesktopSettingsStore(fileURL: directory).clear())
        XCTAssertTrue(FileManager.default.fileExists(atPath: marker.path))
    }

    func testRoundTripStoresOnlyEditablePathAndOptionalConfigurationValues() throws {
        let location = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: location) }
        let store = DesktopSettingsStore(fileURL: location.appendingPathComponent("settings.json"))
        let settings = DesktopSettingsDocument(
            manifestPath: "/data/manifest.json",
            indexRoot: "/data/index",
            modelProfilePath: "/data/profile.json",
            sourceManifestPaths: ["/data/source-a.json", "/data/source-b.json"],
            expectedAttestationSHA256: String(repeating: "a", count: 64),
            allowedInventoryRoot: "/data/source-media",
            attributeVerifiedOccurrences: false,
            hybridConfigPath: "/data/hybrid.json",
            videoConfigPath: "/data/video.json"
        )

        try store.save(settings)

        XCTAssertEqual(try store.load(), settings)
        let written = try String(contentsOf: store.fileURL, encoding: .utf8)
        XCTAssertFalse(written.localizedCaseInsensitiveContains("token"))
        XCTAssertFalse(written.localizedCaseInsensitiveContains("secret"))
        XCTAssertFalse(written.contains("bookmark"))
        XCTAssertEqual(try FileManager.default.attributesOfItem(atPath: store.fileURL.path)[.posixPermissions] as? NSNumber, 0o600)
    }

    func testMalformedDocumentThrowsInsteadOfSilentlyUsingDefaults() throws {
        let location = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: location) }
        let store = DesktopSettingsStore(fileURL: location.appendingPathComponent("settings.json"))
        try FileManager.default.createDirectory(at: location, withIntermediateDirectories: true)
        try Data("{ nope".utf8).write(to: store.fileURL)

        XCTAssertThrowsError(try store.load())
    }

    func testClearRemovesDocumentAndMissingFileIsEmpty() throws {
        let location = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: location) }
        let store = DesktopSettingsStore(fileURL: location.appendingPathComponent("settings.json"))

        XCTAssertNil(try store.load())
        try store.save(DesktopSettingsDocument(manifestPath: "/data/manifest.json"))
        try store.clear()
        XCTAssertNil(try store.load())
    }

    @MainActor
    func testModelLoadsSettingsAlongsideExplicitDevelopmentRuntimeAndEmptyManifestReloadClears() throws {
        let location = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: location) }
        let store = DesktopSettingsStore(fileURL: location.appendingPathComponent("settings.json"))
        try store.save(DesktopSettingsDocument(
            manifestPath: "/saved/manifest.json", indexRoot: "/saved/index",
            sourceManifestPaths: ["/saved/source.json"], attributeVerifiedOccurrences: false
        ))
        let suite = "VIPDesktopSettingsTests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }

        let model = DiscoveryModel(
            launcherArguments: ["--development-runtime", "--python-path", "/bundled/python3", "--project-root", "/bundled/project"],
            workspacePreferenceDefaults: defaults,
            desktopSettingsStore: store
        )
        XCTAssertEqual(model.pythonPath, "/bundled/python3")
        XCTAssertEqual(model.projectRoot, "/bundled/project")
        XCTAssertEqual(model.manifestPath, "/saved/manifest.json")
        XCTAssertEqual(model.indexRoot, "/saved/index")
        XCTAssertEqual(model.sourceManifestPaths, ["/saved/source.json"])
        XCTAssertFalse(model.attributeVerifiedOccurrences)

        try store.save(DesktopSettingsDocument())
        model.reloadDesktopSettings()
        XCTAssertEqual(model.manifestPath, "")
        XCTAssertEqual(model.indexRoot, "")
        XCTAssertTrue(model.sourceManifestPaths.isEmpty)
    }

    @MainActor
    func testIsolatedPreferenceModelDoesNotReadApplicationSettings() throws {
        let location = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: location) }
        let store = DesktopSettingsStore(fileURL: location.appendingPathComponent("settings.json"))
        try store.save(DesktopSettingsDocument(manifestPath: "/saved/manifest.json"))
        let suite = "VIPDesktopSettingsTests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }

        let model = DiscoveryModel(workspacePreferenceDefaults: defaults)

        XCTAssertTrue(model.manifestPath.isEmpty)
        XCTAssertTrue(model.settingsFileStatus.contains("not been saved"))
    }
}
