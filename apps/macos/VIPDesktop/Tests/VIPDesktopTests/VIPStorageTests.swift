import XCTest
@testable import VIPDesktop

private actor ConcurrencyTracker {
    private var active = 0
    private(set) var peak = 0

    func enter() {
        active += 1
        if active > peak { peak = active }
    }

    func exit() {
        active -= 1
    }
}

final class VIPStorageTests: XCTestCase {
    func testFailureDecodesDocumentedErrorCodesWithDistinctMessages() {
        let cases: [(String, VIPStorage.Failure)] = [
            ("STORAGE_RELEASE_MISMATCH", .storageReleaseMismatch),
            ("STORAGE_INTERPRETER_MISMATCH", .storageInterpreterMismatch),
            ("INVALID_PUBLIC_KEY", .invalidPublicKey),
            ("WRONG_PUBLISHER", .wrongPublisher),
            ("INVALID_NAME", .invalidName),
            ("ROLLBACK_OR_FORK", .rollbackOrFork),
            ("DESTINATION_EXISTS", .destinationExists),
            ("STALE_LIBRARY_GENERATION", .staleLibraryGeneration),
            ("NO_PREVIEW", .noPreview),
            ("LAUNCH_AGENT_FAILED", .launchAgentFailed),
        ]
        let generic = VIPStorage.Failure.unavailable.errorDescription
        for (token, expected) in cases {
            let data = Data("{\"error_code\":\"\(token)\"}\n".utf8)
            let decoded = VIPStorage.Failure.decode(stderrData: data)
            XCTAssertEqual(decoded, expected)
            XCTAssertNotNil(decoded.errorDescription)
            XCTAssertNotEqual(decoded.errorDescription, generic)
        }
    }

    func testFailureFallsBackToUnavailableOnUnknownOrMalformedStderr() {
        let samples = [
            Data(),
            Data("not json at all".utf8),
            Data("{\"error_code\":\"UNLISTED_CODE\"}".utf8),
        ]
        for sample in samples {
            XCTAssertEqual(VIPStorage.Failure.decode(stderrData: sample), .unavailable)
        }
    }

    func testExecuteReturnsStdoutAndDecodesStructuredStderrOnFailure() async throws {
        let okLaunch = StorageProcessLaunch(
            executableURL: URL(fileURLWithPath: "/bin/sh"),
            arguments: ["-c", "cat"],
            inputData: Data("{\"ok\":true}".utf8)
        )
        let output = try await VIPStorage.execute(okLaunch)
        XCTAssertEqual(String(data: output, encoding: .utf8), "{\"ok\":true}")

        let failLaunch = StorageProcessLaunch(
            executableURL: URL(fileURLWithPath: "/bin/sh"),
            arguments: ["-c", "printf '{\"error_code\":\"WRONG_PUBLISHER\"}\\n' >&2; exit 1"],
            inputData: Data()
        )
        do {
            _ = try await VIPStorage.execute(failLaunch)
            XCTFail("Expected VIPStorage.Failure.wrongPublisher")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .wrongPublisher)
        }
    }

    func testExecuteTerminatesChildProcessOnTaskCancellation() async {
        let launch = StorageProcessLaunch(
            executableURL: URL(fileURLWithPath: "/bin/sleep"),
            arguments: ["30"],
            inputData: Data()
        )
        let task = Task { try await VIPStorage.execute(launch) }
        try? await Task.sleep(nanoseconds: 100_000_000)
        task.cancel()
        do {
            _ = try await task.value
            XCTFail("Expected CancellationError")
        } catch is CancellationError {
            // Expected structured cancellation.
        } catch {
            XCTFail("Unexpected error: \(error)")
        }
    }

    func testPortablePreviewLimiterCapsConcurrencyToThree() async throws {
        let limiter = PortablePreviewLimiter(limit: PortablePreviewLimiter.maximumConcurrentRequests)
        let tracker = ConcurrencyTracker()
        XCTAssertEqual(PortablePreviewLimiter.maximumConcurrentRequests, 3)

        try await withThrowingTaskGroup(of: Void.self) { group in
            for _ in 0..<10 {
                group.addTask {
                    try await limiter.withPermit {
                        await tracker.enter()
                        try await Task.sleep(nanoseconds: 40_000_000)
                        await tracker.exit()
                    }
                }
            }
            try await group.waitForAll()
        }

        let peak = await tracker.peak
        XCTAssertLessThanOrEqual(peak, 3)
        XCTAssertGreaterThanOrEqual(peak, 1)
    }

    func testPortablePreviewLimiterCancelsQueuedWaiterImmediately() async {
        let limiter = PortablePreviewLimiter(limit: 1)
        let holder = Task {
            try await limiter.withPermit {
                try await Task.sleep(nanoseconds: 5_000_000_000)
            }
        }
        try? await Task.sleep(nanoseconds: 50_000_000)
        let waiter = Task {
            try await limiter.withPermit { return 1 }
        }
        try? await Task.sleep(nanoseconds: 50_000_000)
        waiter.cancel()
        do {
            _ = try await waiter.value
            XCTFail("Expected CancellationError for queued waiter")
        } catch is CancellationError {
            // Expected queued cancellation.
        } catch {
            XCTFail("Unexpected error: \(error)")
        }
        holder.cancel()
    }
}
