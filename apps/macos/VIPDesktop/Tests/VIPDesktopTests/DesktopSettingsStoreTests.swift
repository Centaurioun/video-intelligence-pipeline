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

extension DesktopSettingsStoreTests {
    @MainActor
    func testSavedAppearanceSurvivesRestartAndManualReload() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))
        let original = DiscoveryModel(desktopSettingsStore: store)
        let desired = WorkspacePresentation(layout: .research, display: .filmstrip,
            inspectorOpen: false, appearance: .dark, density: .compact)
        original.workspacePresentation = desired
        original.saveDesktopSettings()
        let reopened = DiscoveryModel(desktopSettingsStore: store)
        XCTAssertEqual(reopened.workspacePresentation, desired)
        reopened.workspacePresentation = WorkspacePresentation()
        reopened.reloadDesktopSettings()
        XCTAssertEqual(reopened.workspacePresentation, desired)
        try store.save(DesktopSettingsDocument(manifestPath: "/legacy"))
        reopened.reloadDesktopSettings()
        XCTAssertEqual(reopened.workspacePresentation, desired)
        XCTAssertEqual(reopened.manifestPath, "/legacy")
    }
}

extension DesktopSettingsStoreTests {
    @MainActor
    func testFinderExplainsMissingSettingsAndRejectsFutureAppearanceVersion() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))
        let model = DiscoveryModel(desktopSettingsStore: store)
        model.saveDesktopSettings()
        var document = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: store.fileURL)) as? [String: Any])
        var appearance = try XCTUnwrap(document["presentation"] as? [String: Any])
        appearance["version"] = 77
        document["presentation"] = appearance
        try JSONSerialization.data(withJSONObject: document).write(to: store.fileURL)
        XCTAssertThrowsError(try store.load())
        model.workspacePresentation.appearance = .light
        model.reloadDesktopSettings()
        XCTAssertEqual(model.workspacePresentation.appearance, .light)
        model.clearDesktopSettings()
        model.revealDesktopSettings()
        XCTAssertTrue(model.settingsFileStatus.contains("Save Settings"))
    }

    @MainActor
    func testSettingsJSONTakesPrecedenceOverUserDefaultsWithoutClobberingDisk() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))
        let suite = "VIPDesktopSettingsPrecedenceTests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }

        let defaultsPresentation = WorkspacePresentation(
            layout: .gallery, display: .list, inspectorOpen: true, appearance: .light, density: .comfortable
        )
        WorkspacePreferenceStore(defaults: defaults).save(defaultsPresentation)

        let diskPresentation = WorkspacePresentation(
            layout: .research, display: .filmstrip, inspectorOpen: false, appearance: .dark, density: .compact
        )
        var diskDoc = DesktopSettingsDocument(manifestPath: "/saved/manifest.json")
        diskDoc.presentation = WorkspacePreferenceRecord(diskPresentation)
        try store.save(diskDoc)

        let model = DiscoveryModel(workspacePreferenceDefaults: defaults, desktopSettingsStore: store)
        XCTAssertEqual(model.workspacePresentation, diskPresentation)
        XCTAssertEqual(model.savedDesktopPresentation, diskPresentation)
        XCTAssertFalse(model.hasUnsavedPresentationChanges)

        // Live UI change updates in-memory/UserDefaults state without clobbering settings.json.
        model.workspacePresentation.appearance = .light
        XCTAssertTrue(model.hasUnsavedPresentationChanges)
        XCTAssertEqual(model.savedDesktopPresentation?.appearance, .dark)
        XCTAssertEqual(try store.load()?.presentation?.appearance, .dark)

        // Restart without explicit Save Settings still respects authoritative settings.json.
        let reopenedBeforeSave = DiscoveryModel(workspacePreferenceDefaults: defaults, desktopSettingsStore: store)
        XCTAssertEqual(reopenedBeforeSave.workspacePresentation.appearance, .dark)
        XCTAssertFalse(reopenedBeforeSave.hasUnsavedPresentationChanges)

        // Explicit Save Settings persists the new appearance to settings.json.
        model.saveDesktopSettings()
        XCTAssertFalse(model.hasUnsavedPresentationChanges)
        XCTAssertEqual(model.savedDesktopPresentation?.appearance, .light)
        XCTAssertEqual(try store.load()?.presentation?.appearance, .light)

        let reopenedAfterSave = DiscoveryModel(workspacePreferenceDefaults: defaults, desktopSettingsStore: store)
        XCTAssertEqual(reopenedAfterSave.workspacePresentation.appearance, .light)
        XCTAssertFalse(reopenedAfterSave.hasUnsavedPresentationChanges)
    }

    @MainActor
    func testExternalSettingsJSONEditRespectedOnReloadAndClearPreservesCurrentAppearance() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))
        let suite = "VIPDesktopSettingsReloadTests.\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }

        let model = DiscoveryModel(workspacePreferenceDefaults: defaults, desktopSettingsStore: store)
        model.workspacePresentation.appearance = .dark
        model.saveDesktopSettings()

        var externallyEdited = try XCTUnwrap(try store.load())
        var externalPresentation = model.workspacePresentation
        externalPresentation.appearance = .system
        externallyEdited.presentation = WorkspacePreferenceRecord(externalPresentation)
        try store.save(externallyEdited)

        model.reloadDesktopSettings()
        XCTAssertEqual(model.workspacePresentation.appearance, .system)
        XCTAssertEqual(model.savedDesktopPresentation?.appearance, .system)
        XCTAssertFalse(model.hasUnsavedPresentationChanges)

        model.clearDesktopSettings()
        XCTAssertNil(model.savedDesktopPresentation)
        XCTAssertFalse(model.hasUnsavedPresentationChanges)

        let reopened = DiscoveryModel(workspacePreferenceDefaults: defaults, desktopSettingsStore: store)
        XCTAssertEqual(reopened.workspacePresentation.appearance, .system)
    }
}
