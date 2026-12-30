import XCTest
@testable import VIPDesktop

final class StorageBackupViewTests: XCTestCase {
    func testStatusDecodesOptionalBackupFieldsAndReaderPermissions() throws {
        let json = """
        {"backups":[{"library_id":"a","versions":[3,2],"payload_bytes":1024,"automatic":true,"saved":3,"retry":null}],
         "readers":[{"library_id":"b","name":"Reader","visual":false,"search":true}],"free_bytes":4096}
        """
        let status = try JSONDecoder().decode(StorageBackupStatus.self, from: Data(json.utf8))
        XCTAssertEqual(status.backups.first?.versions, [3, 2])
        XCTAssertEqual(status.backups.first?.saved, 3)
        XCTAssertNil(status.backups.first?.retry)
        XCTAssertEqual(status.readers.first?.search, true)
        XCTAssertEqual(status.readers.first?.visual, false)
        XCTAssertEqual(status.free_bytes, 4096)
    }

    func testMissingRequiredStatusIsRejected() {
        XCTAssertThrowsError(try JSONDecoder().decode(StorageBackupStatus.self, from: Data("{}".utf8)))
    }
}

extension StorageBackupViewTests {
    func testBackupFeedbackReplacesOldResultAndRejectsOverlappingWork() {
        var activity = BackupActivity()
        XCTAssertTrue(activity.begin("Verifying A…"))
        activity.finish("A verified")
        XCTAssertTrue(activity.begin("Verifying B…"))
        XCTAssertEqual(activity.message, "Verifying B…")
        XCTAssertFalse(activity.begin("Refreshing…"))
        XCTAssertEqual(activity.message, "Verifying B…")
        activity.finish(nil)
        XCTAssertNil(activity.message)
        XCTAssertFalse(activity.busy)
    }

    func testBackupActivityIgnoresCancellationAndShowsTypedFailureMessage() {
        var activity = BackupActivity()
        XCTAssertTrue(activity.begin("Refreshing storage…"))
        activity.finish(error: CancellationError())
        XCTAssertNil(activity.message)
        XCTAssertFalse(activity.busy)

        XCTAssertTrue(activity.begin("Updating storage…"))
        activity.finish(error: VIPStorage.Failure.invalidPublicKey)
        XCTAssertEqual(activity.message, VIPStorage.Failure.invalidPublicKey.errorDescription)
        XCTAssertFalse(activity.busy)
    }
}
