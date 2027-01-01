import XCTest
@testable import VIPDesktop

final class MCPAccessTests: XCTestCase {
    private func fixture() throws -> URL {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        addTeardownBlock { try FileManager.default.removeItem(at: folder) }
        let url = folder.appendingPathComponent("management.json")
        let bytes = Data(#"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"extra":7}"#.utf8)
        try bytes.write(to: url)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        return url
    }

    func testLegacyRoundTripAndRevocation() throws {
        let url = try fixture()
        let initialBytes = try Data(contentsOf: url)
        var state = try MCPAccess(file: url)
        XCTAssertFalse(state.folders)
        XCTAssertFalse(state.read)
        XCTAssertFalse(state.write)
        XCTAssertTrue(state.hasFolders)
        XCTAssertEqual(state.folderCount, 1)
        XCTAssertFalse(state.hasSessionCapabilities)
        XCTAssertFalse(state.hasChanges)
        XCTAssertEqual(try Data(contentsOf: url), initialBytes)

        state.read = true
        XCTAssertTrue(state.hasChanges)
        try state.save()

        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let caps = try XCTUnwrap(raw["session_capabilities"] as? [String: Any])
        XCTAssertNil(raw["folders"])
        XCTAssertNotNil(raw["paused_folders"])
        XCTAssertEqual(raw["collection_read"] as? Bool, true)
        XCTAssertEqual(raw["collection_write"] as? Bool, false)
        XCTAssertEqual(caps["allow_library_management"] as? Bool, false)
        XCTAssertEqual(caps["allow_collection_read"] as? Bool, true)
        XCTAssertEqual(caps["allow_collection_write"] as? Bool, false)
        XCTAssertEqual(raw["extra"] as? Int, 7)

        var saved = try MCPAccess(file: url)
        XCTAssertTrue(saved.hasSessionCapabilities)
        XCTAssertTrue(saved.hasFolders)
        XCTAssertEqual(saved.folderCount, 1)
        XCTAssertFalse(saved.folders)
        XCTAssertTrue(saved.read)
        XCTAssertFalse(saved.write)

        saved.folders = true
        try saved.save()
        let reenabled = try MCPAccess(file: url)
        XCTAssertTrue(reenabled.folders)
        XCTAssertTrue(reenabled.read)
        XCTAssertFalse(reenabled.write)
        XCTAssertThrowsError(try state.save())
    }

    func testNonDictionarySessionCapabilitiesFailClosed() throws {
        let invalidPayloads = [
            #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":true}"#,
            #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":["allow_collection_read"]}"#,
            #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":"allow_all"}"#,
            #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":null}"#,
        ]
        for payload in invalidPayloads {
            let workspace = try workspaceFixture(json: payload)
            let url = workspace.appendingPathComponent("config/management.json")
            let access = try MCPAccess(file: url)
            XCTAssertFalse(access.hasSessionCapabilities)
            XCTAssertTrue(access.hasFolders)
            XCTAssertEqual(access.folderCount, 1)
            XCTAssertFalse(access.folders)
            XCTAssertFalse(access.read)
            XCTAssertFalse(access.write)
        }
    }

    func testUnsafeFilesAreRejected() throws {
        let url = try fixture()
        let link = url.appendingPathExtension("link")
        try FileManager.default.createSymbolicLink(at: link, withDestinationURL: url)
        XCTAssertThrowsError(try MCPAccess(file: link))
        try FileManager.default.setAttributes([.posixPermissions: 0o644], ofItemAtPath: url.path)
        XCTAssertThrowsError(try MCPAccess(file: url))
    }

    private func workspaceFixture(json: String?, fileMode: Int = 0o600) throws -> URL {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let config = root.appendingPathComponent("config", isDirectory: true)
        try FileManager.default.createDirectory(at: config, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: root.path)
        addTeardownBlock { try? FileManager.default.removeItem(at: root) }
        if let json {
            let url = config.appendingPathComponent("management.json")
            try Data(json.utf8).write(to: url)
            try FileManager.default.setAttributes([.posixPermissions: fileMode], ofItemAtPath: url.path)
        }
        return root
    }

    func testPanelStateReloadsAcrossRapidWorkspaceSwitchesABA() throws {
        let workspaceA = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        let workspaceB = try workspaceFixture(
            json: #"{"paused_folders":{"archive":{"index":true}},"collection_read":false,"collection_write":true,"session_capabilities":{"allow_library_management":false,"allow_collection_read":false,"allow_collection_write":true}}"#
        )
        var state = MCPAccessPanelState()

        state.syncWorkspace(workspaceA.path)
        XCTAssertEqual(state.workspace, workspaceA.path)
        XCTAssertEqual(state.access?.folders, true)
        XCTAssertEqual(state.access?.read, true)
        XCTAssertEqual(state.access?.write, false)
        XCTAssertNil(state.unconfiguredNote)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.syncWorkspace(workspaceB.path)
        XCTAssertEqual(state.workspace, workspaceB.path)
        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, false)
        XCTAssertEqual(state.access?.write, true)
        XCTAssertNil(state.unconfiguredNote)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.syncWorkspace(workspaceA.path)
        XCTAssertEqual(state.workspace, workspaceA.path)
        XCTAssertEqual(state.access?.folders, true)
        XCTAssertEqual(state.access?.read, true)
        XCTAssertEqual(state.access?.write, false)
        XCTAssertNil(state.unconfiguredNote)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
    }

    func testPanelStateMissingSessionCapabilitiesShowsNoteWithoutAutoWritingAndSavesSingleToggle() throws {
        let legacyJSON = #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"extra":7}"#
        let workspace = try workspaceFixture(json: legacyJSON)
        let fileURL = workspace.appendingPathComponent("config/management.json")
        let beforeBytes = try Data(contentsOf: fileURL)

        var state = MCPAccessPanelState()
        state.syncWorkspace(workspace.path)

        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, false)
        XCTAssertEqual(state.access?.write, false)
        XCTAssertEqual(state.access?.folderCount, 1)
        XCTAssertEqual(state.access?.hasFolders, true)
        XCTAssertEqual(state.access?.hasSessionCapabilities, false)
        XCTAssertNotNil(state.unconfiguredNote)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
        XCTAssertEqual(try Data(contentsOf: fileURL), beforeBytes)

        state.update(\.read, to: true)
        XCTAssertTrue(state.edited)
        XCTAssertEqual(state.message, "Unsaved changes")
        state.apply()

        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "Saved.")
        XCTAssertNil(state.unconfiguredNote)
        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, true)
        XCTAssertEqual(state.access?.write, false)

        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: fileURL)) as? [String: Any])
        let caps = try XCTUnwrap(raw["session_capabilities"] as? [String: Any])
        XCTAssertEqual(caps["allow_library_management"] as? Bool, false)
        XCTAssertEqual(caps["allow_collection_read"] as? Bool, true)
        XCTAssertEqual(caps["allow_collection_write"] as? Bool, false)
        XCTAssertEqual(raw["extra"] as? Int, 7)
    }

    func testPanelStateDirtyStateClearsWhenToggleIsReverted() throws {
        let workspace = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        let fileURL = workspace.appendingPathComponent("config/management.json")
        let beforeBytes = try Data(contentsOf: fileURL)

        var state = MCPAccessPanelState()
        state.reload(for: workspace.path)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.update(\.write, to: true)
        XCTAssertTrue(state.edited)
        XCTAssertEqual(state.message, "Unsaved changes")

        state.update(\.write, to: false)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
        XCTAssertEqual(try Data(contentsOf: fileURL), beforeBytes)
    }

    func testPanelStateDiscardsPendingEditsOnWorkspaceSwitchAndPreservesDisk() throws {
        let workspaceA = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        let workspaceB = try workspaceFixture(
            json: #"{"folders":{"vault":{"index":true}},"collection_read":false,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":false,"allow_collection_write":false}}"#
        )
        var state = MCPAccessPanelState()
        state.reload(for: workspaceA.path)

        state.update(\.write, to: true)
        XCTAssertTrue(state.edited)
        XCTAssertEqual(state.message, "Unsaved changes")
        XCTAssertEqual(state.access?.write, true)

        state.syncWorkspace(workspaceB.path)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
        XCTAssertEqual(state.access?.read, false)
        XCTAssertEqual(state.access?.write, false)

        state.syncWorkspace(workspaceA.path)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
        XCTAssertEqual(state.access?.write, false)
        let diskA = try MCPAccess(file: workspaceA.appendingPathComponent("config/management.json"))
        XCTAssertFalse(diskA.write)
    }

    func testPanelStateFailedReloadClearsStaleGrantsWithoutDefaultingTrue() throws {
        let validWorkspace = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":true}}"#
        )
        let missingWorkspace = try workspaceFixture(json: nil)
        let insecureWorkspace = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":true}}"#,
            fileMode: 0o644
        )
        var state = MCPAccessPanelState()
        state.reload(for: validWorkspace.path)
        XCTAssertNotNil(state.access)
        state.update(\.read, to: false)
        XCTAssertTrue(state.edited)

        state.syncWorkspace(missingWorkspace.path)
        XCTAssertNil(state.access)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "A private, valid management.json is required.")
        state.apply()
        XCTAssertNil(state.access)

        state.reload(for: validWorkspace.path)
        XCTAssertNotNil(state.access)
        state.syncWorkspace(insecureWorkspace.path)
        XCTAssertNil(state.access)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "A private, valid management.json is required.")
    }

    @MainActor
    func testPanelStateApplyPersistsChangesAndPanelPreservesPublicInitializer() throws {
        let workspaceA = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        var state = MCPAccessPanelState()
        state.reload(for: workspaceA.path)
        state.update(\.write, to: true)
        state.apply()

        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "Saved.")
        XCTAssertEqual(state.access?.write, true)
        let diskA = try MCPAccess(file: workspaceA.appendingPathComponent("config/management.json"))
        XCTAssertTrue(diskA.write)

        let panel = MCPAccessPanel(workspace: workspaceA.path)
        XCTAssertEqual(panel.workspace, workspaceA.path)
    }
}
