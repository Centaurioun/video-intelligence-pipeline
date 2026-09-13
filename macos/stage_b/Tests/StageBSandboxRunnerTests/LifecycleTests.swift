import XCTest
@testable import StageBSandboxRunner

final class LifecycleTests: XCTestCase {
    private var shell: URL { URL(fileURLWithPath: "/bin/sh") }

    func testParentOwnsChildAndGracefullyTerminatesIt() throws {
        let controller = ChildLifecycleController(gracefulTimeout: 0.5)
        let pid = try controller.launch(executableURL: shell, arguments: ["-c", "trap 'exit 0' TERM; sleep 10"], environment: ["PATH": "/bin:/usr/bin"])
        let record = try controller.terminate(reason: .terminate)
        XCTAssertEqual(record.childPID, pid)
        XCTAssertTrue(record.graceful)
        XCTAssertFalse(record.forced)
        XCTAssertFalse(record.postCleanupAlive)
        XCTAssertNil(controller.childPID)
    }

    func testUncooperativeChildIsForceKilledWithinBound() throws {
        let controller = ChildLifecycleController(gracefulTimeout: 0.0, pollInterval: 0.005)
        let uncooperative = URL(fileURLWithPath: "/usr/bin/perl")
        _ = try controller.launch(executableURL: uncooperative, arguments: ["-e", "$SIG{TERM} = 'IGNORE'; sleep 10;"], environment: ["PATH": "/bin:/usr/bin"])
        let started = Date()
        let record = try controller.terminate(reason: .terminate)
        XCTAssertTrue(record.forced)
        XCTAssertFalse(record.graceful)
        XCTAssertFalse(record.postCleanupAlive)
        XCTAssertLessThan(Date().timeIntervalSince(started), 1.0)
    }

    func testSecondChildCannotBeLaunchedWhileOwnedChildRuns() throws {
        let controller = ChildLifecycleController(gracefulTimeout: 0.1)
        _ = try controller.launch(executableURL: shell, arguments: ["-c", "sleep 10"], environment: ["PATH": "/bin:/usr/bin"])
        XCTAssertThrowsError(try controller.launch(executableURL: shell)) { error in
            XCTAssertEqual(error as? ChildLifecycleError, .alreadyRunning)
        }
        _ = try controller.terminate()
    }
}
