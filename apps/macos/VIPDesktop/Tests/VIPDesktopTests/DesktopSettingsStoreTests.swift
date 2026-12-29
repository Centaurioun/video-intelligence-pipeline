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

    func testLoadAndSaveRejectSymlinksWithoutMutatingTarget() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsSymlinkTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])

        let sentinelURL = directory.appendingPathComponent("sentinel.json")
        let sentinelStore = DesktopSettingsStore(fileURL: sentinelURL)
        let originalDoc = DesktopSettingsDocument(manifestPath: "/sentinel/manifest.json")
        try sentinelStore.save(originalDoc)
        let sentinelBytesBefore = try Data(contentsOf: sentinelURL)

        let linkURL = directory.appendingPathComponent("settings.json")
        try FileManager.default.createSymbolicLink(at: linkURL, withDestinationURL: sentinelURL)
        let linkStore = DesktopSettingsStore(fileURL: linkURL)

        XCTAssertThrowsError(try linkStore.load()) { error in
            XCTAssertEqual(error as? SettingsStoreError, .invalidFileType)
        }
        XCTAssertThrowsError(try linkStore.save(DesktopSettingsDocument(manifestPath: "/evil/manifest.json"))) { error in
            XCTAssertEqual(error as? SettingsStoreError, .invalidFileType)
        }
        XCTAssertEqual(try Data(contentsOf: sentinelURL), sentinelBytesBefore)
        let contents = try FileManager.default.contentsOfDirectory(atPath: directory.path)
        XCTAssertEqual(Set(contents), ["sentinel.json", "settings.json"])

        let symlinkDir = directory.appendingPathComponent("linked-dir")
        let realDir = directory.appendingPathComponent("real-dir", isDirectory: true)
        try FileManager.default.createDirectory(at: realDir, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        try FileManager.default.createSymbolicLink(at: symlinkDir, withDestinationURL: realDir)
        let dirLinkStore = DesktopSettingsStore(fileURL: symlinkDir.appendingPathComponent("settings.json"))
        XCTAssertThrowsError(try dirLinkStore.save(DesktopSettingsDocument(manifestPath: "/evil"))) { error in
            XCTAssertEqual(error as? SettingsStoreError, .invalidFileType)
        }
        XCTAssertTrue(try FileManager.default.contentsOfDirectory(atPath: realDir.path).isEmpty)
    }

    func testLoadRejectsOversizedAndHardlinkedFiles() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsSizeTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])

        let oversizedURL = directory.appendingPathComponent("oversized.json")
        let oversizedPayload = Data("{\"schemaVersion\":1,\"manifestPath\":\"".utf8)
            + Data(repeating: UInt8(ascii: "a"), count: 1_048_577)
            + Data("\"}".utf8)
        try oversizedPayload.write(to: oversizedURL)
        XCTAssertThrowsError(try DesktopSettingsStore(fileURL: oversizedURL).load())

        let hardlinkSource = directory.appendingPathComponent("source.json")
        try DesktopSettingsStore(fileURL: hardlinkSource).save(DesktopSettingsDocument(manifestPath: "/ok"))
        let hardlinkCopy = directory.appendingPathComponent("hardlink.json")
        try FileManager.default.linkItem(at: hardlinkSource, to: hardlinkCopy)
        XCTAssertThrowsError(try DesktopSettingsStore(fileURL: hardlinkCopy).load()) { error in
            XCTAssertEqual(error as? SettingsStoreError, .invalidFileType)
        }
    }

    func testEmptyFileThrowsDecodingErrorAndFailedSaveLeavesNoTempFiles() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsCleanupTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])

        let emptyURL = directory.appendingPathComponent("empty.json")
        try Data().write(to: emptyURL)
        XCTAssertThrowsError(try DesktopSettingsStore(fileURL: emptyURL).load())

        let targetDir = directory.appendingPathComponent("existing-dir", isDirectory: true)
        try FileManager.default.createDirectory(at: targetDir, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        XCTAssertThrowsError(try DesktopSettingsStore(fileURL: targetDir).save(DesktopSettingsDocument(manifestPath: "/x")))
        let remaining = try FileManager.default.contentsOfDirectory(atPath: directory.path)
        XCTAssertEqual(Set(remaining), ["empty.json", "existing-dir"])
    }

    func testSaveCreatesTempFileWith0600ModeAndCleansUpOnFailure() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsTempModeTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))

        var observedTempPermissions: NSNumber?
        try store.save(DesktopSettingsDocument(manifestPath: "/first")) { tempURL in
            observedTempPermissions = try FileManager.default.attributesOfItem(atPath: tempURL.path)[.posixPermissions] as? NSNumber
        }
        XCTAssertEqual(observedTempPermissions, 0o600)
        XCTAssertEqual(try store.load()?.manifestPath, "/first")

        struct SimulatedFailure: Error {}
        XCTAssertThrowsError(
            try store.save(DesktopSettingsDocument(manifestPath: "/second")) { tempURL in
                let tempPerms = try FileManager.default.attributesOfItem(atPath: tempURL.path)[.posixPermissions] as? NSNumber
                XCTAssertEqual(tempPerms, 0o600)
                throw SimulatedFailure()
            }
        )
        XCTAssertEqual(try store.load()?.manifestPath, "/first")
        let remaining = try FileManager.default.contentsOfDirectory(atPath: directory.path)
        XCTAssertEqual(remaining, ["settings.json"])
    }

    func testSaveRejectsUnsupportedSchemaVersionWithoutCreatingTempFiles() throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("VIPDesktopSettingsVersionTests-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        let store = DesktopSettingsStore(fileURL: directory.appendingPathComponent("settings.json"))
        var invalidDoc = DesktopSettingsDocument(manifestPath: "/bad")
        invalidDoc.schemaVersion = 99
        XCTAssertThrowsError(try store.save(invalidDoc)) { error in
            XCTAssertEqual(error as? SettingsStoreError, .unsupportedVersion)
        }
        XCTAssertTrue(try FileManager.default.contentsOfDirectory(atPath: directory.path).isEmpty)
    }
}
