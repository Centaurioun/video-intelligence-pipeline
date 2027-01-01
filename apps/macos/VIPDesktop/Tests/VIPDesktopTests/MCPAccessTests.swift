import XCTest
@testable import VIPDesktop

final class MCPAccessTests: XCTestCase {
    private func fixture(json: String) throws -> URL {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        addTeardownBlock { try? FileManager.default.removeItem(at: folder) }
        let url = folder.appendingPathComponent("management.json")
        let bytes = Data(json.utf8)
        try bytes.write(to: url)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        return url
    }

    private func legacyFixture() throws -> URL {
        try fixture(json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"extra":7}"#)
    }

    private func configuredFixture() throws -> URL {
        try fixture(json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false},"extra":7}"#)
    }

    func testConfiguredRoundTripAndRevocation() throws {
        let url = try configuredFixture()
        var state = try MCPAccess(file: url)
        XCTAssertEqual(state.capabilityState, .configured)
        XCTAssertTrue(state.folders && state.read && !state.write)
        state.folders = false
        state.read = false
        try state.save()
        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        XCTAssertNil(raw["folders"])
        XCTAssertNotNil(raw["paused_folders"])
        XCTAssertEqual(raw["collection_read"] as? Bool, false)
        XCTAssertEqual(raw["extra"] as? Int, 7)
        var paused = try MCPAccess(file: url)
        XCTAssertEqual(paused.capabilityState, .configured)
        XCTAssertFalse(paused.read || paused.write || paused.folders)
        paused.folders = true
        try paused.save()
        XCTAssertTrue(try MCPAccess(file: url).folders)
        XCTAssertThrowsError(try state.save())
    }

    func testLegacyFileFailsClosedWithoutEscalatingOnSingleToggleSave() throws {
        let url = try legacyFixture()
        let originalBytes = try Data(contentsOf: url)
        var state = try MCPAccess(file: url)
        XCTAssertEqual(state.capabilityState, .missingSessionCapabilities)
        XCTAssertTrue(state.hasLegacyGrants)
        XCTAssertFalse(state.folders || state.read || state.write)
        XCTAssertEqual(try Data(contentsOf: url), originalBytes)

        state.write = true
        try state.save()

        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        let flags = try XCTUnwrap(raw["session_capabilities"] as? [String: Any])
        XCTAssertEqual(flags["allow_library_management"] as? Bool, false)
        XCTAssertEqual(flags["allow_collection_read"] as? Bool, false)
        XCTAssertEqual(flags["allow_collection_write"] as? Bool, true)
        XCTAssertEqual(raw["extra"] as? Int, 7)
        XCTAssertNil(raw["folders"])
        XCTAssertNotNil(raw["paused_folders"])

        let reloaded = try MCPAccess(file: url)
        XCTAssertEqual(reloaded.capabilityState, .configured)
        XCTAssertFalse(reloaded.folders)
        XCTAssertFalse(reloaded.read)
        XCTAssertTrue(reloaded.write)
    }

    func testSharedContractFixtureParity() throws {
        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let fixtureURL = root.appendingPathComponent("tests/fixtures/mcp_access_contract.json")
        let payload = try XCTUnwrap(
            JSONSerialization.jsonObject(with: Data(contentsOf: fixtureURL)) as? [String: Any]
        )
        let cases = try XCTUnwrap(payload["cases"] as? [[String: Any]])
        XCTAssertFalse(cases.isEmpty)

        for entry in cases {
            let caseID = try XCTUnwrap(entry["id"] as? String)
            let managementJSON = try XCTUnwrap(entry["management_json"] as? [String: Any])
            let expected = try XCTUnwrap(entry["expected_effective"] as? [String: Bool])
            let expectedStateRaw = try XCTUnwrap(entry["expected_swift_state"] as? String)
            let expectedState = try XCTUnwrap(CapabilityConfigState(rawValue: expectedStateRaw))

            let jsonBytes = try JSONSerialization.data(withJSONObject: managementJSON, options: [.sortedKeys])
            let jsonString = try XCTUnwrap(String(data: jsonBytes, encoding: .utf8))
            let url = try fixture(json: jsonString)
            let access = try MCPAccess(file: url)

            XCTAssertEqual(access.folders, try XCTUnwrap(expected["folders"]), "folders mismatch for \(caseID)")
            XCTAssertEqual(access.read, try XCTUnwrap(expected["read"]), "read mismatch for \(caseID)")
            XCTAssertEqual(access.write, try XCTUnwrap(expected["write"]), "write mismatch for \(caseID)")
            XCTAssertEqual(access.capabilityState, expectedState, "capabilityState mismatch for \(caseID)")
        }
    }

    func testUnsafeFilesAreRejected() throws {
        let url = try legacyFixture()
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
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.syncWorkspace(workspaceB.path)
        XCTAssertEqual(state.workspace, workspaceB.path)
        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, false)
        XCTAssertEqual(state.access?.write, true)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.syncWorkspace(workspaceA.path)
        XCTAssertEqual(state.workspace, workspaceA.path)
        XCTAssertEqual(state.access?.folders, true)
        XCTAssertEqual(state.access?.read, true)
        XCTAssertEqual(state.access?.write, false)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
    }

    func testPanelStateDiscardsPendingEditsOnWorkspaceSwitchAndPreservesDisk() throws {
        let workspaceA = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        let workspaceB = try workspaceFixture(
            json: #"{"folders":{"vault":{"index":true}},"collection_read":false,"collection_write":false,"session_capabilities":{"allow_library_management":false,"allow_collection_read":false,"allow_collection_write":false}}"#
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

    func testPanelStateDirtyTrackingReflectsRealToggleDiffs() throws {
        let workspaceA = try workspaceFixture(
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false,"session_capabilities":{"allow_library_management":true,"allow_collection_read":true,"allow_collection_write":false}}"#
        )
        var state = MCPAccessPanelState()
        state.reload(for: workspaceA.path)

        state.update(\.write, to: false)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")

        state.update(\.write, to: true)
        XCTAssertTrue(state.edited)
        XCTAssertEqual(state.message, "Unsaved changes")

        state.update(\.write, to: false)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "")
    }

    func testPanelStateExplicitDefaultSavePersistsFailClosedDefaultsWithoutAutoWritingOnLoad() throws {
        let legacyJSON = #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":true,"extra":"keep"}"#
        let workspace = try workspaceFixture(json: legacyJSON)
        let fileURL = workspace.appendingPathComponent("config/management.json")
        let initialBytes = try Data(contentsOf: fileURL)

        var state = MCPAccessPanelState()
        state.reload(for: workspace.path)
        XCTAssertEqual(try Data(contentsOf: fileURL), initialBytes)
        XCTAssertEqual(state.access?.capabilityState, .missingSessionCapabilities)
        XCTAssertNotNil(state.access?.capabilityNotice)
        XCTAssertTrue(state.needsExplicitDefaultsSave)
        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, false)
        XCTAssertEqual(state.access?.write, false)

        state.saveExplicitDefaults()

        XCTAssertEqual(state.message, "Saved explicit defaults.")
        XCTAssertFalse(state.edited)
        XCTAssertFalse(state.needsExplicitDefaultsSave)
        XCTAssertEqual(state.access?.capabilityState, .configured)
        XCTAssertNil(state.access?.capabilityNotice)

        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: fileURL)) as? [String: Any])
        let flags = try XCTUnwrap(raw["session_capabilities"] as? [String: Any])
        XCTAssertEqual(flags["allow_library_management"] as? Bool, false)
        XCTAssertEqual(flags["allow_collection_read"] as? Bool, false)
        XCTAssertEqual(flags["allow_collection_write"] as? Bool, false)
        XCTAssertEqual(raw["extra"] as? String, "keep")
        XCTAssertNil(raw["folders"])
        XCTAssertNotNil(raw["paused_folders"])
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
            json: #"{"folders":{"studio":{"index":true}},"collection_read":true,"collection_write":false}"#
        )
        var state = MCPAccessPanelState()
        state.reload(for: workspaceA.path)
        XCTAssertEqual(state.access?.capabilityState, .missingSessionCapabilities)
        state.update(\.write, to: true)
        state.apply()

        XCTAssertFalse(state.edited)
        XCTAssertEqual(state.message, "Saved.")
        XCTAssertEqual(state.access?.write, true)
        XCTAssertEqual(state.access?.folders, false)
        XCTAssertEqual(state.access?.read, false)
        let diskA = try MCPAccess(file: workspaceA.appendingPathComponent("config/management.json"))
        XCTAssertEqual(diskA.capabilityState, .configured)
        XCTAssertTrue(diskA.write)
        XCTAssertFalse(diskA.folders)
        XCTAssertFalse(diskA.read)

        let panel = MCPAccessPanel(workspace: workspaceA.path)
        XCTAssertEqual(panel.workspace, workspaceA.path)
    }
}
