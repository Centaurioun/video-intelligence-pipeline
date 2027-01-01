import Darwin
import Foundation
import XCTest
@testable import VIPDesktop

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

    func testPreCancelledRequestSkipsSubprocessLaunch() async throws {
        let marker = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-storage-marker-\(UUID().uuidString)")
        let workspace = try makeSyntheticWorkspace(scriptBody: "cat >/dev/null; touch '\(marker.path)'")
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

    func testMissingConfigDoesNotDiscloseFileSystemErrors() async throws {
        let workspace = FileManager.default.temporaryDirectory
            .appendingPathComponent("private-workspace-\(UUID())")
        do {
            _ = try await VIPStorage.request(workspace, ["action": "status"])
            XCTFail("Expected missing configuration to fail")
        } catch {
            XCTAssertEqual(error as? VIPStorage.Failure, .unavailable)
        }
    }

    func testOversizedStdoutIsRejectedInsteadOfReturningPartialData() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        cat >/dev/null
        exec dd if=/dev/zero bs=1024 count=4097
        """)
        do {
            _ = try await VIPStorage.request(workspace, ["action": "status"])
            XCTFail("Oversized reply accepted")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .unavailable)
        }
    }
}

extension VIPStorageTests {
    private func waitForMarker(_ file: URL) async throws -> pid_t {
        let deadline = ContinuousClock.now + .seconds(4)
        while ContinuousClock.now < deadline {
            if let text = try? String(contentsOf: file, encoding: .utf8),
               let pid = Int32(text.trimmingCharacters(in: .whitespacesAndNewlines)), pid > 1 {
                return pid
            }
            try await Task.sleep(for: .milliseconds(20))
        }
        throw FixtureError.markerNotWritten
    }

    private enum FixtureError: Error { case markerNotWritten }

    func testCancellationReapsTermIgnoringHelperEvenWithBlockedPipes() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        trap '' TERM
        echo $$ > "$0.pid"
        exec sleep 6
        """)
        let task = Task {
            try await VIPStorage.request(workspace, [
                "action": "search", "query": String(repeating: "x", count: 96 * 1024)
            ])
        }
        defer { task.cancel() }
        let pid = try await waitForMarker(workspace.appendingPathComponent("shim.sh.pid"))
        let start = ContinuousClock.now
        task.cancel()
        do {
            _ = try await task.value
            XCTFail("Cancelled request returned data")
        } catch is CancellationError {
            XCTAssertLessThan(start.duration(to: .now), .seconds(2))
            let status = kill(pid, 0)
            let code = errno
            XCTAssertEqual(status, -1)
            XCTAssertEqual(code, ESRCH)
        }
    }

    func testEarlyInputClosureCannotReportSuccessOrSignalTheDesktop() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        exec 0<&-
        printf '{}'
        """)
        do {
            _ = try await VIPStorage.request(workspace, [
                "action": "search", "query": String(repeating: "x", count: 96 * 1024)
            ])
            XCTFail("An incomplete request was accepted")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .unavailable)
        }
    }

    func testPreviewCallsShareThreeSlotsAndQueuedCancellationDoesNotLaunch() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        cat >/dev/null
        touch "$0.started.$$"
        exec sleep 6
        """)
        let tasks = (0..<7).map { _ in
            Task { try await VIPStorage.request(workspace, ["action": "preview"]) }
        }
        defer { tasks.forEach { $0.cancel() } }
        func launches() throws -> Int {
            try FileManager.default.contentsOfDirectory(atPath: workspace.path)
                .filter { $0.hasPrefix("shim.sh.started.") }.count
        }
        let deadline = ContinuousClock.now + .seconds(4)
        while try launches() < 3, ContinuousClock.now < deadline {
            try await Task.sleep(for: .milliseconds(20))
        }
        XCTAssertEqual(try launches(), 3)
        tasks.forEach { $0.cancel() }
        for task in tasks {
            do {
                _ = try await task.value
                XCTFail("Preview request survived cancellation")
            } catch is CancellationError {}
        }
        XCTAssertEqual(try launches(), 3)

        let next = try makeSyntheticWorkspace(scriptBody: "cat")
        let data = try await VIPStorage.request(next, ["action": "preview"])
        XCTAssertEqual(try JSONDecoder().decode([String: String].self, from: data), ["action": "preview"])
    }

    func testFullDuplexCommunicationDrainsStderrAndStdoutBeforeHelperReads() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        dd if=/dev/zero bs=1024 count=128 >&2 2>/dev/null
        dd if=/dev/zero bs=1024 count=128 2>/dev/null
        cat
        """)
        let args = ["query": String(repeating: "x", count: 96 * 1024), "action": "search"]
        let data = try await VIPStorage.request(workspace, args)
        XCTAssertEqual(data.prefix(128 * 1024), Data(count: 128 * 1024))
        XCTAssertEqual(try JSONDecoder().decode([String: String].self, from: data.dropFirst(128 * 1024)), args)
    }

    func testHelperErrorsMapOnlyKnownCodesAndNeverRevealRawDetails() async throws {
        let samples: [(String, VIPStorage.Failure)] = [
            (#"{"error_code":"WRONG_PUBLISHER","detail":"private-data"}"#, .wrongPublisher),
            ("Traceback private-data\nRuntimeError: STORAGE_RELEASE_MISMATCH", .storageReleaseMismatch),
            ("ValueError: INVALID_NAME", .invalidName),
            ("PermissionError: private-data", .permissionDenied),
            ("Traceback in private-data/INVALID_NAME", .unavailable),
            (#"{"error_code":"private-data"}"#, .unavailable),
            ("ValueError: private-data/WRONG_PUBLISHER", .unavailable)
        ]
        for (line, expected) in samples {
            let workspace = try makeSyntheticWorkspace(scriptBody: """
            cat >/dev/null
            printf '%s\\n' '\(line)' >&2
            exit 1
            """)
            do {
                _ = try await VIPStorage.request(workspace, ["action": "import"])
                XCTFail("Nonzero exit treated as successful")
            } catch let failure as VIPStorage.Failure {
                XCTAssertEqual(failure, expected)
                XCTAssertFalse(failure.localizedDescription.contains("private-data"))
            }
        }
    }

    func testDoesNotClassifyCodesOutsideStderrLimit() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        cat >/dev/null
        dd if=/dev/zero bs=1024 count=128 >&2 2>/dev/null
        printf '\\n{"error_code":"WRONG_PUBLISHER"}\\n' >&2
        exit 1
        """)
        do {
            _ = try await VIPStorage.request(workspace, ["action": "import"])
            XCTFail("Expected an error")
        } catch let failure as VIPStorage.Failure {
            XCTAssertEqual(failure, .unavailable)
        }
    }

    func testPortableReplyPreservesSamplesAndDirectSearchWireFormat() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        cat > "$0.request"
        echo '{"status":"OK","library_id":"generated","samples":[]}'
        """)
        let request = workspace.appendingPathComponent("shim.sh.request")
        for args in [["action": "samples", "offset": "0", "limit": "32"],
                     ["action": "search", "query": "piruet"]] {
            let reply = try await AllVideosMatch.portableReply(workspace, args)
            XCTAssertEqual(reply.library_id, "generated")
            XCTAssertEqual(try JSONDecoder().decode([String: String].self, from: Data(contentsOf: request)), args)
        }
        _ = try await AllVideosMatch.portableReply(
            workspace, ["action": "search", "query": "piruet"], expandTerms: true
        )
        let assisted = try JSONSerialization.jsonObject(with: Data(contentsOf: request)) as? [String: Any]
        XCTAssertEqual(assisted?["expand_terms"] as? Bool, true)
        do {
            _ = try await AllVideosMatch.portableReply(workspace, ["action": "samples"], expandTerms: true)
            XCTFail("Sampling must never expand a query")
        } catch let error as VIPStorage.Failure {
            XCTAssertEqual(error, .invalidAction)
        }
    }

    func testSearchExpansionIsBooleanAndLegacyFieldsStayStrings() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: "cat")
        let args = ["action": "search", "query": "true", "limit": "10"]
        struct Query: Decodable {
            let expand_terms: Bool?
            let query: String
            let limit: String
        }
        for enabled in [true, false] {
            let data = try await VIPStorage.request(workspace, args, expandTerms: enabled)
            let query = try JSONDecoder().decode(Query.self, from: data)
            XCTAssertEqual(query.expand_terms, enabled)
            XCTAssertEqual(query.limit, "10")
            XCTAssertEqual(query.query, "true")
        }
        let legacy = try await VIPStorage.request(workspace, args)
        XCTAssertEqual(try JSONDecoder().decode([String: String].self, from: legacy), args)
    }
}

extension VIPStorageTests {
    func testCancellationReachesDescendantHoldingPipesAfterHelperExits() async throws {
        let workspace = try makeSyntheticWorkspace(scriptBody: """
        cat >/dev/null
        /bin/sh -c 'trap "" TERM; echo $$ > "$0.child"; exec sleep 6' "$0" &
        exit 0
        """)
        let task = Task { try await VIPStorage.request(workspace, ["action": "status"]) }
        defer { task.cancel() }
        let pid = try await waitForMarker(workspace.appendingPathComponent("shim.sh.child"))
        let start = ContinuousClock.now
        task.cancel()
        do {
            _ = try await task.value
            XCTFail("Inherited pipe was left open")
        } catch is CancellationError {
            while kill(pid, 0) == 0, start.duration(to: .now) < .seconds(2) {
                try await Task.sleep(for: .milliseconds(20))
            }
            let status = kill(pid, 0)
            let code = errno
            XCTAssertEqual(status, -1)
            XCTAssertEqual(code, ESRCH)
            XCTAssertLessThan(start.duration(to: .now), .seconds(2))
        }
    }
}
