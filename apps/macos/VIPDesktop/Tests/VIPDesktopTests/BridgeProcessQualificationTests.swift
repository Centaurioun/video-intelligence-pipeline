import XCTest
import Foundation
@testable import VIPDesktop

/// Bounded actual-process qualification suite for UNI-H3-C03.
/// Every test is fail-closed gated behind `VIP_C03_QUALIFICATION_CASE` and
/// `VIP_C03_QUALIFICATION_EVIDENCE_DIR` so ordinary `swift test` runs launch zero processes.
final class BridgeProcessQualificationTests: XCTestCase {

    private func requireAuthorizedCase(_ caseName: String) throws -> URL {
        let env = ProcessInfo.processInfo.environment
        guard env["VIP_C03_QUALIFICATION_CASE"] == caseName,
              let dir = env["VIP_C03_QUALIFICATION_EVIDENCE_DIR"], !dir.isEmpty else {
            throw XCTSkip("Actual-process qualification case \(caseName) requires explicit VIP_C03_QUALIFICATION_CASE opt-in.")
        }
        return URL(fileURLWithPath: dir, isDirectory: true)
    }

    private static func waitForRecord(
        in fileURL: URL,
        event: String,
        timeout: TimeInterval = 5.0
    ) -> [String: Any]? {
        let deadline = Date().addingTimeInterval(timeout)
        while Date() < deadline {
            if let text = try? String(contentsOf: fileURL, encoding: .utf8) {
                for line in text.split(separator: "\n") {
                    if let data = line.data(using: .utf8),
                       let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                       (obj["event"] as? String) == event {
                        return obj
                    }
                }
            }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return nil
    }

    private func nowMonotonicMs(_ start: UInt64) -> Double {
        Double(DispatchTime.now().uptimeNanoseconds - start) / 1_000_000.0
    }

    private func makeFixtureConfig(mode: String, recordPath: String, tag: String = "A") -> BridgeLaunchConfiguration {
        let script = """
        import json, os, signal, sys, time
        signal.alarm(18)
        mode = sys.argv[1]
        record_path = sys.argv[2]
        tag = sys.argv[3]
        def rec(event, **extra):
            payload = {"event": event, "pid": os.getpid(), "tag": tag, "ts_monotonic": time.monotonic(), **extra}
            with open(record_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(payload, separators=(",", ":")) + "\\n")
                fh.flush()
                os.fsync(fh.fileno())
        def on_term(signum, _frame):
            rec("sigterm_received", signum=signum)
            sys.exit(0)
        signal.signal(signal.SIGTERM, on_term)
        rec("ready")
        for line in sys.stdin:
            req = json.loads(line)
            req_id = req["request_id"]
            rec("request_consumed", request_id=req_id, operation=req["operation"])
            if mode == "block_after_consume":
                time.sleep(15.0)
                break
            if mode == "exit_after_consume":
                rec("exiting_without_response", request_id=req_id)
                sys.exit(7)
            resp = {
                "protocol_version": 1,
                "request_id": req_id,
                "status": "OK",
                "result": {"status": "OK", "candidates": [], "pid": os.getpid(), "tag": tag},
            }
            sys.stdout.write(json.dumps(resp, separators=(",", ":")) + "\\n")
            sys.stdout.flush()
            rec("response_flushed", request_id=req_id)
        rec("stdin_eof")
        """
        return BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", script, mode, recordPath, tag],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
    }

    // MARK: - Case 1: Initial startup/stop overlap after child creation and before install

    func testCase1_InitialStartupStopOverlapAfterChildCreationBeforeInstall() throws {
        let dir = try requireAuthorizedCase("case1")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordURL = dir.appendingPathComponent("case1_child.jsonl")
        try? FileManager.default.removeItem(at: recordURL)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 5.0)
        let stopIssued = DispatchSemaphore(value: 0)
        bridge.beforeInstallHook = { [weak bridge] _ in
            _ = Self.waitForRecord(in: recordURL, event: "ready", timeout: 5.0)
            let target = bridge
            DispatchQueue.global().async {
                stopIssued.signal()
                target?.stop()
            }
            _ = stopIssued.wait(timeout: .now() + 2.0)
            Thread.sleep(forTimeInterval: 0.03)
        }

        let cfg = makeFixtureConfig(mode: "normal", recordPath: recordURL.path, tag: "case1")
        XCTAssertThrowsError(try bridge.start(configuration: cfg)) { err in
            XCTAssertEqual(err as? BridgeError, .stopped)
        }
        let elapsedMs = nowMonotonicMs(t0)
        XCTAssertLessThan(elapsedMs, 5000.0)
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        let readyRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "ready", timeout: 1.0))
        XCTAssertNotNil(readyRec["pid"])
        print("QUAL_CASE1 PASS elapsed_ms=\(String(format: "%.2f", elapsedMs)) pid=\(readyRec["pid"] ?? "nil")")
    }

    // MARK: - Case 2: Blocked child I/O interruption and caller unwind

    func testCase2_BlockedChildIOInterruptionAndCallerUnwind() throws {
        let dir = try requireAuthorizedCase("case2")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordURL = dir.appendingPathComponent("case2_child.jsonl")
        try? FileManager.default.removeItem(at: recordURL)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 10.0)
        defer { bridge.stop() }
        try bridge.start(configuration: makeFixtureConfig(mode: "block_after_consume", recordPath: recordURL.path, tag: "case2"))
        let readyRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "ready", timeout: 5.0))

        final class ErrorBox: @unchecked Sendable {
            private let lock = NSLock()
            private var _err: Error?
            var err: Error? { get { lock.lock(); defer { lock.unlock() }; return _err } set { lock.lock(); _err = newValue; lock.unlock() } }
        }
        let unwound = expectation(description: "blocked caller unwound")
        let box = ErrorBox()
        DispatchQueue.global().async {
            do {
                _ = try bridge.search(query: "case2-blocked", topK: 5)
            } catch {
                box.err = error
            }
            unwound.fulfill()
        }

        let consumedRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "request_consumed", timeout: 5.0))
        bridge.stop()
        wait(for: [unwound], timeout: 5.0)

        let elapsedMs = nowMonotonicMs(t0)
        let bridgeErr = try XCTUnwrap(box.err as? BridgeError)
        XCTAssertTrue(bridgeErr.mayHaveBeenExecutedOrDebited)
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertLessThan(elapsedMs, 5000.0)
        print("QUAL_CASE2 PASS elapsed_ms=\(String(format: "%.2f", elapsedMs)) pid=\(readyRec["pid"] ?? "nil") req=\(consumedRec["request_id"] ?? "nil") err=\(bridgeErr)")
    }

    // MARK: - Case 3: Child exit after exact request submission, typed uncertainty and retirement

    func testCase3_ChildExitAfterRequestSubmissionTypedUncertaintyAndRetirement() throws {
        let dir = try requireAuthorizedCase("case3")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordURL = dir.appendingPathComponent("case3_child.jsonl")
        try? FileManager.default.removeItem(at: recordURL)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 5.0)
        defer { bridge.stop() }
        try bridge.start(configuration: makeFixtureConfig(mode: "exit_after_consume", recordPath: recordURL.path, tag: "case3"))
        let readyRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "ready", timeout: 5.0))

        var caught: BridgeError?
        do {
            _ = try bridge.search(query: "case3-exit", topK: 5)
            XCTFail("Expected post-write exit error")
        } catch let err as BridgeError {
            caught = err
        }

        let elapsedMs = nowMonotonicMs(t0)
        let err = try XCTUnwrap(caught)
        XCTAssertTrue(err.mayHaveBeenExecutedOrDebited)
        let consumedRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "request_consumed", timeout: 2.0))
        XCTAssertNotNil(consumedRec["request_id"])
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertLessThan(elapsedMs, 5000.0)
        print("QUAL_CASE3 PASS elapsed_ms=\(String(format: "%.2f", elapsedMs)) pid=\(readyRec["pid"] ?? "nil") req=\(consumedRec["request_id"] ?? "nil") err=\(err)")
    }

    // MARK: - Case 4: Wrong-generation cleanup rejection while live, then exact-generation retirement

    func testCase4_WrongGenerationCleanupRejectionThenExactGenerationRetirement() throws {
        let dir = try requireAuthorizedCase("case4")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordURL = dir.appendingPathComponent("case4_child.jsonl")
        try? FileManager.default.removeItem(at: recordURL)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 5.0)
        defer { bridge.stop() }
        try bridge.start(configuration: makeFixtureConfig(mode: "normal", recordPath: recordURL.path, tag: "case4"))
        let genA = try XCTUnwrap(bridge.currentGenerationID)
        let readyRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "ready", timeout: 5.0))

        _ = try bridge.search(query: "before-wrong-stop", topK: 5)
        XCTAssertTrue(bridge.isCurrentProcessRunning)

        let fabricatedWrongGen = BridgeGenerationID(sequence: genA.sequence + 99)
        XCTAssertFalse(bridge.stop(expectedGeneration: fabricatedWrongGen))
        XCTAssertTrue(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.currentGenerationID, genA)

        // Live child continues to serve promptly after wrong-generation cleanup rejection
        _ = try bridge.search(query: "after-wrong-stop", topK: 5)
        XCTAssertTrue(bridge.isCurrentProcessRunning)

        // Exact-generation retirement succeeds
        XCTAssertTrue(bridge.stop(expectedGeneration: genA))
        let elapsedMs = nowMonotonicMs(t0)
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertLessThan(elapsedMs, 5000.0)
        print("QUAL_CASE4 PASS elapsed_ms=\(String(format: "%.2f", elapsedMs)) pid=\(readyRec["pid"] ?? "nil") gen=\(genA)")
    }

    // MARK: - Case 5: DiscoveryModel deinit after confirmed fixture readiness

    @MainActor
    func testCase5_DiscoveryModelDeinitAfterConfirmedFixtureReadiness() throws {
        let dir = try requireAuthorizedCase("case5")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordURL = dir.appendingPathComponent("case5_child.jsonl")
        try? FileManager.default.removeItem(at: recordURL)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 5.0)
        let readyPID: Any
        do {
            let model = DiscoveryModel(bridge: bridge)
            try model.bridge.start(configuration: makeFixtureConfig(mode: "normal", recordPath: recordURL.path, tag: "case5"))
            let readyRec = try XCTUnwrap(Self.waitForRecord(in: recordURL, event: "ready", timeout: 5.0))
            readyPID = try XCTUnwrap(readyRec["pid"])
            XCTAssertTrue(model.bridge.isCurrentProcessRunning)
        }
        // DiscoveryModel has now deinitialized and called bridge.stop(reason: .deinitShutdown)
        let elapsedMs = nowMonotonicMs(t0)
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertLessThan(elapsedMs, 5000.0)
        print("QUAL_CASE5 PASS elapsed_ms=\(String(format: "%.2f", elapsedMs)) pid=\(readyPID)")
    }

    // MARK: - Case 6: Replacement after confirmed retirement; Gen B responds promptly while alive

    func testCase6_ReplacementStartsAfterRetirementAndGenBRespondsPromptlyWhileAlive() throws {
        let dir = try requireAuthorizedCase("case6")
        let t0 = DispatchTime.now().uptimeNanoseconds
        let recordA = dir.appendingPathComponent("case6_genA.jsonl")
        let recordB = dir.appendingPathComponent("case6_genB.jsonl")
        try? FileManager.default.removeItem(at: recordA)
        try? FileManager.default.removeItem(at: recordB)

        let bridge = PythonBridge(retirementTimeout: 5.0, readTimeout: 5.0)
        defer { bridge.stop() }

        // Generation A
        try bridge.start(configuration: makeFixtureConfig(mode: "normal", recordPath: recordA.path, tag: "genA"))
        let genA = try XCTUnwrap(bridge.currentGenerationID)
        let readyA = try XCTUnwrap(Self.waitForRecord(in: recordA, event: "ready", timeout: 5.0))
        let tReqA = nowMonotonicMs(t0)
        let respA = try bridge.search(query: "gen-a-query", topK: 5)
        let tRespA = nowMonotonicMs(t0)
        XCTAssertFalse(respA.isEmpty)
        XCTAssertTrue(bridge.isCurrentProcessRunning, "Gen A must remain alive immediately after prompt response")

        // Replace with Generation B
        try bridge.start(configuration: makeFixtureConfig(mode: "normal", recordPath: recordB.path, tag: "genB"))
        let genB = try XCTUnwrap(bridge.currentGenerationID)
        XCTAssertNotEqual(genA, genB)
        let readyB = try XCTUnwrap(Self.waitForRecord(in: recordB, event: "ready", timeout: 5.0))
        let pidA = try XCTUnwrap(readyA["pid"] as? Int)
        let pidB = try XCTUnwrap(readyB["pid"] as? Int)
        XCTAssertNotEqual(pidA, pidB)

        let tReqB = nowMonotonicMs(t0)
        let respB = try bridge.search(query: "gen-b-query", topK: 5)
        let tRespB = nowMonotonicMs(t0)
        XCTAssertFalse(respB.isEmpty)
        // The exact predicate that failed in Codex EX-077 after 36.5s!
        XCTAssertTrue(bridge.isCurrentProcessRunning, "Gen B MUST remain alive immediately after prompt response")
        XCTAssertLessThan(tRespB - tReqB, 2000.0, "Gen B response must arrive promptly while child is alive")

        bridge.stop()
        let totalMs = nowMonotonicMs(t0)
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertLessThan(totalMs, 5000.0)
        print("QUAL_CASE6 PASS total_ms=\(String(format: "%.2f", totalMs)) genA_resp_ms=\(String(format: "%.2f", tRespA - tReqA)) genB_resp_ms=\(String(format: "%.2f", tRespB - tReqB)) pidA=\(pidA) pidB=\(pidB)")
    }
}
