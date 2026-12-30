import Darwin
import Foundation
import XCTest
@testable import VIPDesktop

private actor ConcurrencyRecorder {
    private var current = 0
    private(set) var peak = 0

    func enter() {
        current += 1
        if current > peak { peak = current }
    }

    func leave() {
        current = max(0, current - 1)
    }
}

final class VIPStorageTests: XCTestCase {
    private func makeSyntheticWorkspace(scriptBody: String) throws -> URL {
        let workspace = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-storage-test-\(UUID().uuidString)", isDirectory: true)
        let configDir = workspace.appendingPathComponent("config", isDirectory: true)
        let storageDir = workspace.appendingPathComponent("storage", isDirectory: true)
        try FileManager.default.createDirectory(at: configDir, withIntermediateDirectories: true)
        try FileManager.default.createDirectory(at: storageDir, withIntermediateDirectories: true)

        let shimURL = workspace.appendingPathComponent("shim.sh")
        let script = "#!/bin/sh\n\(scriptBody)\n"
        try script.write(to: shimURL, atomically: true, encoding: .utf8)
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: shimURL.path)
        try shimURL.path.write(
            to: configDir.appendingPathComponent("python-executable"),
            atomically: true,
            encoding: .utf8
        )
        try "".write(
            to: storageDir.appendingPathComponent("start.py"),
            atomically: true,
            encoding: .utf8
        )
        addTeardownBlock {
            try? FileManager.default.removeItem(at: workspace)
        }
        return workspace
    }

    func testRunOffPoolExecutesOnDedicatedIOQueue() async throws {
        let ranOnQueue = try await VIPStorage.runOffPool {
            dispatchPrecondition(condition: .onQueue(VIPStorage.ioQueue))
            return true
        }
        XCTAssertTrue(ranOnQueue)
    }

    func testClassifyFailureMapsAllAllowlistedTokensToSafeDescriptions() {
        let cases: [(String, VIPStorage.Failure)] = [
            ("STORAGE_RELEASE_MISMATCH", .releaseMismatch),
            ("STORAGE_INTERPRETER_MISMATCH", .interpreterMismatch),
            ("WRONG_PUBLISHER", .wrongPublisher),
            ("INVALID_NAME", .invalidName),
            ("ROLLBACK_OR_FORK", .rollbackOrFork),
            ("UNORDERED_EXPORT", .unorderedExport),
            ("INVALID_VAULT", .invalidVault),
            ("INVALID_AGENT", .invalidAgent),
            ("STALE_LIBRARY_GENERATION", .staleLibraryGeneration),
            ("SOURCE_NOT_FOUND", .sourceNotFound),
            ("NO_PREVIEW", .noPreview),
            ("FileExistsError", .destinationExists),
            ("non-hexadecimal", .invalidPublicKey),
            ("PermissionError", .permissionDenied),
            ("No space left on device", .noSpaceLeft),
            ("launchctl", .launchAgentFailed),
        ]

        for (token, expected) in cases {
            let raw = "Traceback: /Users/private/secret/publisher.key \(token) raw_detail"
            let failure = VIPStorage.classifyFailure(stderr: Data(raw.utf8))
            XCTAssertEqual(failure, expected)
            let description = failure.errorDescription ?? ""
            XCTAssertFalse(description.isEmpty)
            XCTAssertFalse(description.contains("/Users/private"))
            XCTAssertFalse(description.contains("raw_detail"))
            XCTAssertFalse(description.contains("Traceback"))
        }
    }

    func testClassifyFailureFallsBackToUnavailableWithoutLeakingStderr() {
        let unknown = Data("RuntimeError: /Users/alice/vault/publisher.key unexpected_secret".utf8)
        let failure = VIPStorage.classifyFailure(stderr: unknown)
        XCTAssertEqual(failure, .unavailable)
        let description = failure.errorDescription ?? ""
        XCTAssertFalse(description.contains("/Users/alice"))
        XCTAssertFalse(description.contains("unexpected_secret"))
        XCTAssertEqual(VIPStorage.classifyFailure(stderr: Data()), .unavailable)
    }

    func testPreviewLimiterCapsConcurrencyAtThree() async throws {
        let limiter = StorageConcurrencyLimiter(limit: VIPStorage.maximumConcurrentPreviews)
        let recorder = ConcurrencyRecorder()

        try await withThrowingTaskGroup(of: Void.self) { group in
            for _ in 0..<8 {
                group.addTask {
                    try await limiter.withPermit {
                        await recorder.enter()
                        try await Task.sleep(nanoseconds: 40_000_000)
                        await recorder.leave()
                    }
                }
            }
            try await group.waitForAll()
        }

        let peak = await recorder.peak
        XCTAssertGreaterThanOrEqual(peak, 1)
        XCTAssertLessThanOrEqual(peak, 3)
    }

    func testPreviewLimiterHonorsCancellationForWaitingCallers() async throws {
        let limiter = StorageConcurrencyLimiter(limit: 1)
        let blocker = Task {
            try await limiter.withPermit {
                try await Task.sleep(nanoseconds: 300_000_000)
            }
        }
        try await Task.sleep(nanoseconds: 30_000_000)

        let waiter = Task {
            try await limiter.withPermit {
                XCTFail("Cancelled waiter should not acquire permit")
            }
        }
        try await Task.sleep(nanoseconds: 30_000_000)
        waiter.cancel()

        do {
            try await waiter.value
            XCTFail("Expected CancellationError")
        } catch is CancellationError {
            // Expected.
        }
        try await blocker.value
    }

    func testPreCancelledRequestSkipsSubprocessLaunch() async throws {
        let marker = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-storage-marker-\(UUID().uuidString)")
        let workspace = try makeSyntheticWorkspace(scriptBody: "touch '\(marker.path)'")
        addTeardownBlock { try? FileManager.default.removeItem(at: marker) }

        let task = Task {
            while !Task.isCancelled {
                await Task.yield()
            }
            return try await VIPStorage.request(workspace, ["action": "status"])
        }
        task.cancel()

        do {
            _ = try await task.value
            XCTFail("Expected CancellationError")
        } catch is CancellationError {
            XCTAssertFalse(FileManager.default.fileExists(atPath: marker.path))
        }
    }

    private func waitForPID(at url: URL) async throws -> pid_t? {
        for _ in 0..<40 {
            if let text = try? String(contentsOf: url, encoding: .utf8),
               let parsed = Int32(text.trimmingCharacters(in: .whitespacesAndNewlines)) {
                return parsed
            }
            try await Task.sleep(nanoseconds: 25_000_000)
        }
        return nil
    }

    private func waitForProcessExit(pid: pid_t) async throws -> Bool {
        for _ in 0..<20 {
            if kill(pid, 0) != 0 {
                return true
            }
            try await Task.sleep(nanoseconds: 25_000_000)
        }
        return false
    }

    func testCancellingActiveRequestTerminatesSubprocess() async throws {
        let pidFile = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-storage-pid-\(UUID().uuidString)")
        let workspace = try makeSyntheticWorkspace(scriptBody: "echo $$ > '\(pidFile.path)'; exec sleep 30")
        addTeardownBlock { try? FileManager.default.removeItem(at: pidFile) }

        let task = Task {
            try await VIPStorage.request(workspace, ["action": "status"])
        }

        let childPID = try await waitForPID(at: pidFile)
        let pid = try XCTUnwrap(childPID, "Child process did not write PID file")
        task.cancel()
        do {
            _ = try await task.value
            XCTFail("Expected CancellationError")
        } catch is CancellationError {
            // Expected.
        }

        let exited = try await waitForProcessExit(pid: pid)
        XCTAssertTrue(exited, "Cancelled subprocess should be terminated")
    }

    func testRequestCapturesBoundedStderrAndClassifiesWithoutDeadlock() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        printf 'WRONG_PUBLISHER\\n' >&2
        dd if=/dev/zero bs=1024 count=32 2>/dev/null | tr '\\0' 'x' >&2
        exit 1
        """)

        do {
            _ = try await VIPStorage.request(workspace, ["action": "import"])
            XCTFail("Expected VIPStorage.Failure.wrongPublisher")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .wrongPublisher)
        }
    }

    func testRequestTruncatesStderrBeyondSixteenKiB() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        dd if=/dev/zero bs=1024 count=20 2>/dev/null | tr '\\0' 'x' >&2
        printf '\\nWRONG_PUBLISHER\\n' >&2
        exit 1
        """)

        do {
            _ = try await VIPStorage.request(workspace, ["action": "import"])
            XCTFail("Expected VIPStorage.Failure.unavailable")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .unavailable)
        }
    }
}
