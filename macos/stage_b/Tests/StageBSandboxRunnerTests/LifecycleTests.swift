import XCTest
@testable import StageBSandboxRunner

/// A SYNTHETIC lifecycle record built only from the planned interfaces.
/// Defined here so it is never part of a RED reason.
private func syntheticLifecycleRecord(directChildPID: Int32, probeChildPID: Int32?) -> ChildLifecycleRecord {
    ChildLifecycleRecord(childPID: directChildPID, exitStatus: 0, terminationReason: .completed,
                         graceful: true, forced: false, cleanupDurationMilliseconds: 1,
                         postCleanupAlive: false, orphanedChildPIDs: [],
                         censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                         probeChildPID: probeChildPID, workerCensusDigest: "sha256:aaaa")
}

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

    // MARK: - Task 3: ingestion/binding of a SYNTHETIC worker census.
    //
    // No Stage-B probe path is executed here.  The Python worker is the sole
    // pre-cleanup census producer; Swift ingests and binds that observation and
    // performs post-cleanup liveness only.

    func testRunnerIngestsAndBindsAnObservedWorkerCensus() throws {
        let ingest = WorkerCensusIngest(observationState: "OBSERVED",
                                        censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                        workerPID: 100, descendantPIDs: [4242],
                                        errorPrimitive: nil, observationDigest: "sha256:aaaa")
        let (orphans, method) = postCleanupOrphans(ingest: ingest, liveness: { $0 == 4242 })
        XCTAssertEqual(orphans, [4242])
        XCTAssertEqual(method, "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS")
    }

    func testObservedCensusWithNoSurvivorsIsGenuinelyEmpty() throws {
        let ingest = WorkerCensusIngest(observationState: "OBSERVED",
                                        censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                        workerPID: 100, descendantPIDs: [4242],
                                        errorPrimitive: nil, observationDigest: "sha256:aaaa")
        XCTAssertEqual(postCleanupOrphans(ingest: ingest, liveness: { _ in false }).pids, [])
    }

    func testNotObservedCensusNeverBecomesAnEmptyList() throws {
        let ingest = WorkerCensusIngest(observationState: "NOT_OBSERVED",
                                        censusMethod: "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS",
                                        workerPID: 100, descendantPIDs: nil,
                                        errorPrimitive: "PROC_LISTCHILDPIDS_ERRNO:1:pid=100",
                                        observationDigest: nil)
        let (orphans, method) = postCleanupOrphans(ingest: ingest, liveness: { _ in false })
        XCTAssertNil(orphans)
        XCTAssertNil(method)
    }

    func testLifecycleBindsTheDirectChildNotTheProbeChild() throws {
        let record = syntheticLifecycleRecord(directChildPID: 100, probeChildPID: 200)
        XCTAssertEqual(record.childPID, 100)                 // the Python worker PID
        XCTAssertEqual(record.directChildPID, 100)
        XCTAssertNotEqual(record.childPID, record.probeChildPID ?? -1)
    }
}
