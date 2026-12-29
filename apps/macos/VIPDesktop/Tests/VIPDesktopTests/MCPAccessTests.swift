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
        var state = try MCPAccess(file: url)
        XCTAssertTrue(state.folders && state.read && !state.write)
        state.folders = false
        state.read = false
        try state.save()
        let raw = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        XCTAssertNil(raw["folders"])
        XCTAssertEqual(raw["collection_read"] as? Bool, false)
        XCTAssertEqual(raw["extra"] as? Int, 7)
        var paused = try MCPAccess(file: url)
        XCTAssertFalse(paused.read || paused.write || paused.folders)
        paused.folders = true
        try paused.save()
        XCTAssertTrue(try MCPAccess(file: url).folders)
        XCTAssertThrowsError(try state.save())
    }

    func testUnsafeFilesAreRejected() throws {
        let url = try fixture()
        let link = url.appendingPathExtension("link")
        try FileManager.default.createSymbolicLink(at: link, withDestinationURL: url)
        XCTAssertThrowsError(try MCPAccess(file: link))
        try FileManager.default.setAttributes([.posixPermissions: 0o644], ofItemAtPath: url.path)
        XCTAssertThrowsError(try MCPAccess(file: url))
    }
}
