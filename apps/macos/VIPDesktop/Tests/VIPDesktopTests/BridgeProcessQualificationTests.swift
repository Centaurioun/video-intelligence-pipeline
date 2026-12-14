import Foundation
import XCTest
import Darwin
import CryptoKit
@testable import VIPDesktop

/// File evidence records only externally observed wrapper/fixture facts. Private pipe
/// closure and an OS-level process exit notification remain NOT_OBSERVED here.
private final class QualificationEvidence: @unchecked Sendable {
    let directory: URL
    let childFile: URL
    let controllerFile: URL
    private let lock = NSLock()

    init() throws {
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-bridge-qualification-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
        childFile = directory.appendingPathComponent("child.jsonl")
        controllerFile = directory.appendingPathComponent("controller.jsonl")
    }

    func recordController(_ kind: String, generation: UUID? = nil, requestID: String? = nil,
                          invocationID: String? = nil, errorType: String? = nil, result: String? = nil) {
        var readEntry = "NOT_OBSERVED"
        var readReturn = "NOT_OBSERVED"
        var readInterruption = "NOT_OBSERVED"
        var retirement = "NOT_OBSERVED"
        if kind == "read_entered" { readEntry = "OBSERVED" }
        if kind == "read_returned" { readReturn = result ?? "OBSERVED" }
        if kind == "read_interrupted" { readInterruption = result ?? "OBSERVED" }
        if kind == "cleanup_reported_retired" || kind == "interrupt_returned" { retirement = result ?? "NOT_OBSERVED" }
        append(to: controllerFile, record: [
            "kind": kind, "generation": generation?.uuidString as Any? ?? NSNull(),
            "request_id": requestID as Any? ?? NSNull(), "result": result as Any? ?? NSNull(),
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "invocation_id": invocationID as Any? ?? NSNull(), "error_type": errorType as Any? ?? NSNull(),
            "request_id_consumption": "NOT_OBSERVED",
            "forwarding_read_entry": readEntry, "forwarding_read_return": readReturn,
            "forwarding_read_interruption": readInterruption, "forwarding_retirement": retirement,
        ])
    }

    func recordDiagnostic(_ kind: String, generation: UUID, requestID: String? = nil, detail: String? = nil) {
        append(to: controllerFile, record: [
            "kind": kind, "generation": generation.uuidString,
            "request_id": requestID as Any? ?? NSNull(), "detail": detail as Any? ?? NSNull(),
            "monotonic_ns": DispatchTime.now().uptimeNanoseconds,
        ])
    }

    /// Test-owned causal join: production BridgeError intentionally carries no request ID.
    func recordJoinedError(invocationID: String, generation: UUID, requestID: String, errorType: String) {
        append(to: controllerFile, record: [
            "kind": "invocation_error_outcome", "invocation_id": invocationID,
            "generation": generation.uuidString, "request_id": requestID,
            "error_type": errorType, "result": "returned_to_same_invocation",
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
            "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
            "forwarding_retirement": "NOT_OBSERVED",
        ])
    }

    func recordInvocationStarted(invocationID: String, generation: UUID) {
        recordController("invocation_started", generation: generation, invocationID: invocationID,
                         result: "search_call_entered")
    }

    func recordPIDComparison(firstGeneration: UUID, firstPID: Int, secondGeneration: UUID,
                             secondPID: Int, inequality: String) {
        append(to: controllerFile, record: [
            "kind": "generation_pid_comparison", "first_generation": firstGeneration.uuidString,
            "first_pid": firstPID, "second_generation": secondGeneration.uuidString,
            "second_pid": secondPID, "pid_inequality": inequality,
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
            "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
            "forwarding_retirement": "NOT_OBSERVED",
        ])
    }

    func childEvidence() -> [[String: Any]] {
        (try? String(contentsOf: childFile, encoding: .utf8))?.split(separator: "\n").compactMap {
            guard let data = String($0).data(using: .utf8),
                  let value = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return value
        } ?? []
    }

    func controllerEvidence() -> [[String: Any]] {
        (try? String(contentsOf: controllerFile, encoding: .utf8))?.split(separator: "\n").compactMap {
            guard let data = String($0).data(using: .utf8),
                  let value = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return value
        } ?? []
    }

    private func append(to url: URL, record: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: record, options: [.sortedKeys]) else { return }
        lock.lock(); defer { lock.unlock() }
        if !FileManager.default.fileExists(atPath: url.path) {
            _ = FileManager.default.createFile(atPath: url.path, contents: nil, attributes: [.posixPermissions: 0o600])
        }
        guard let handle = try? FileHandle(forWritingTo: url) else { return }
        defer { try? handle.close() }
        _ = try? handle.seekToEnd()
        try? handle.write(contentsOf: data + Data([0x0a]))
        try? FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
    }
}

private final class DiagnosticOutcome: @unchecked Sendable {
    private let lock = NSLock()
    private var storedSuccess: Bool?

    func record(success: Bool) { lock.lock(); storedSuccess = success; lock.unlock() }
    var success: Bool? { lock.lock(); defer { lock.unlock() }; return storedSuccess }
}

/// EX-080 sequential-controller contract (test-only; no production attestation):
/// the supervisor publishes one JSON object at `VIP_C03_CANCEL_REQUEST_PATH` with
/// `run_token`, `expected_generation_uuid`, and `request_uuid`. The monitor accepts
/// only exact UUID matches for this invocation and its sole launched generation.
/// The test then calls the one dedicated PythonBridge.stop(); it never signals or
/// kills the fixture directly. `VIP_C03_RECEIPT_PATH` receives append-only JSONL
/// events binding cancellation receipt, stop invocation/disposition, and controller
/// process/retirement observations. Missing or mismatched request fields fail closed.
/// Bounds: one invocation, one bridge, one launch attempt, one generation, zero
/// retries; 30s generation including retirement, 60s XCTest body, 90s invocation.
/// Coordinating waits cap at 5s; the 18s fixture alarm remains in flight after the
/// diagnostic-only 5s delay classification and before cancellation is acted on.
private final class PhysicalReadCancellationReceipt: @unchecked Sendable {
    struct Request {
        let runToken: UUID
        let generation: UUID
        let request: UUID
    }

    let runToken: UUID
    private let requestURL: URL
    private let receiptURL: URL
    private let lock = NSLock()
    private var acceptedRequest: UUID?
    private var writeFailed = false

    init(environment: [String: String] = ProcessInfo.processInfo.environment) throws {
        guard let token = environment["VIP_C03_RUN_TOKEN"].flatMap(UUID.init(uuidString:)),
              let requestPath = environment["VIP_C03_CANCEL_REQUEST_PATH"],
              let receiptPath = environment["VIP_C03_RECEIPT_PATH"],
              !requestPath.isEmpty, !receiptPath.isEmpty else {
            throw BridgeError.invalidArguments
        }
        runToken = token
        requestURL = URL(fileURLWithPath: requestPath)
        receiptURL = URL(fileURLWithPath: receiptPath)
    }

    func acceptRequest(expectedGeneration: UUID) -> Request? {
        guard let data = try? Data(contentsOf: requestURL),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: String],
              let token = object["run_token"].flatMap(UUID.init(uuidString:)),
              let generation = object["expected_generation_uuid"].flatMap(UUID.init(uuidString:)),
              let request = object["request_uuid"].flatMap(UUID.init(uuidString:)),
              token == runToken, generation == expectedGeneration else {
            return nil
        }
        lock.lock()
        guard acceptedRequest == nil else { lock.unlock(); return nil }
        acceptedRequest = request
        lock.unlock()
        append(["event": "cancellation_received", "run_token": token.uuidString,
                "generation_uuid": generation.uuidString, "request_uuid": request.uuidString,
                "attributed_by": "test_side_exact_token_and_generation_validation"])
        return Request(runToken: token, generation: generation, request: request)
    }

    func cancellationBeforeLaunch() -> Bool {
        guard let data = try? Data(contentsOf: requestURL),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let tokenValue = object["run_token"] as? String,
              let token = UUID(uuidString: tokenValue), token == runToken,
              object["expected_generation_uuid"] is NSNull,
              let requestValue = object["request_uuid"] as? String,
              let request = UUID(uuidString: requestValue) else { return false }
        append(["event": "prelaunch_cancellation_received", "run_token": token.uuidString,
                "generation_uuid": "NONE", "request_uuid": request.uuidString,
                "attributed_by": "test_side_exact_token_validation_before_generation"])
        return true
    }

    func recordStopInvoked(_ request: Request) {
        append(["event": "bridge_stop_invoked", "run_token": request.runToken.uuidString,
                "generation_uuid": request.generation.uuidString, "request_uuid": request.request.uuidString])
    }

    func recordStopReturned(_ request: Request, disposition: BridgeShutdownDisposition) {
        append(["event": "bridge_stop_returned", "run_token": request.runToken.uuidString,
                "generation_uuid": request.generation.uuidString, "request_uuid": request.request.uuidString,
                "disposition": String(describing: disposition)])
    }

    func record(_ event: String, generation: UUID, request: UUID? = nil, detail: String? = nil) {
        var record = ["event": event, "run_token": runToken.uuidString,
                      "generation_uuid": generation.uuidString]
        if let request { record["request_uuid"] = request.uuidString }
        if let detail { record["detail"] = detail }
        append(record)
    }

    var isDurable: Bool {
        lock.lock(); defer { lock.unlock() }
        return !writeFailed && FileManager.default.fileExists(atPath: receiptURL.path)
    }

    private func append(_ event: [String: String]) {
        var timestamped = event
        timestamped["monotonic_ns"] = String(DispatchTime.now().uptimeNanoseconds)
        guard let data = try? JSONSerialization.data(withJSONObject: timestamped, options: [.sortedKeys]) else {
            lock.lock(); writeFailed = true; lock.unlock(); return
        }
        lock.lock(); defer { lock.unlock() }
        let manager = FileManager.default
        if !manager.fileExists(atPath: receiptURL.path) {
            guard manager.createFile(atPath: receiptURL.path, contents: nil, attributes: [.posixPermissions: 0o600]) else {
                writeFailed = true
                return
            }
        }
        guard let handle = try? FileHandle(forWritingTo: receiptURL) else { writeFailed = true; return }
        defer { try? handle.close() }
        do {
            try handle.seekToEnd()
            try handle.write(contentsOf: data + Data([0x0a]))
            try manager.setAttributes([.posixPermissions: 0o600], ofItemAtPath: receiptURL.path)
        } catch {
            writeFailed = true
        }
    }
}

/// Controller-issued, one-use authority for the sole diagnostic XCTest invocation.
/// The environment supplies only the permit location and expected run context; the
/// permit contents and compiled test identity are validated before fixture admission.
private enum PhysicalReadDiagnosticAdmission {
    static let testIdentity = "BridgeProcessQualificationTests/testPhysicalReadDiagnosticUsesRunScopedSingleGenerationCancellation"
    static let schema = "vip-c03-diagnostic-admission-permit-v1"

    struct Context {
        let permitURL: URL
        let reservationURL: URL
        let cancellationURL: URL
        let launchGateURL: URL
        let runToken: String
        let candidateSHA: String
        let testBinarySHA256: String
        let testIdentity: String
    }

    static func context(environment: [String: String] = ProcessInfo.processInfo.environment) throws -> Context {
        guard let permitPath = environment["VIP_C03_ADMISSION_PERMIT_PATH"], !permitPath.isEmpty,
              let reservationPath = environment["VIP_C03_RESERVATION_PATH"], !reservationPath.isEmpty,
              let tokenText = environment["VIP_C03_RUN_TOKEN"],
              let runToken = UUID(uuidString: tokenText), runToken.uuidString == tokenText.uppercased(),
              let candidateSHA = environment["VIP_C03_CANDIDATE_SHA"],
              candidateSHA.range(of: "^[0-9a-f]{40}$", options: .regularExpression) != nil,
              environment["VIP_C03_TEST_IDENTITY"] == testIdentity,
              let cancellationPath = environment["VIP_C03_CANCEL_REQUEST_PATH"],
              let launchGatePath = environment["VIP_C03_LAUNCH_GATE_PATH"],
              let executable = CommandLine.arguments.first, !executable.isEmpty else {
            throw BridgeError.invalidArguments
        }
        let binary = try Data(contentsOf: URL(fileURLWithPath: executable).standardizedFileURL,
                              options: .mappedIfSafe)
        let observedSHA = SHA256.hash(data: binary).map { String(format: "%02x", $0) }.joined()
        return Context(permitURL: URL(fileURLWithPath: permitPath).standardizedFileURL,
                       reservationURL: URL(fileURLWithPath: reservationPath).standardizedFileURL,
                       cancellationURL: URL(fileURLWithPath: cancellationPath).standardizedFileURL,
                       launchGateURL: URL(fileURLWithPath: launchGatePath).standardizedFileURL,
                       runToken: runToken.uuidString, candidateSHA: candidateSHA,
                       testBinarySHA256: observedSHA, testIdentity: testIdentity)
    }

    private static func validate(_ context: Context, now: UInt64,
                                launchesStarted expectedLaunchesStarted: Int = 0) throws {
        let data = try Data(contentsOf: context.permitURL, options: .mappedIfSafe)
        guard data.count <= 16_384,
              let permit = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let schema = permit["schema"] as? String, schema == self.schema,
              let permittedToken = permit["run_token"] as? String, permittedToken == context.runToken,
              let permittedIdentity = permit["test_identity"] as? String, permittedIdentity == context.testIdentity,
              let permittedCandidate = permit["candidate_sha"] as? String, permittedCandidate == context.candidateSHA,
              let binarySHA = permit["test_binary_sha256"] as? String, binarySHA == context.testBinarySHA256,
              let reservationID = permit["reservation_id"] as? String, !reservationID.isEmpty,
              let permittedReservationPath = permit["reservation_path"] as? String,
              URL(fileURLWithPath: permittedReservationPath).standardizedFileURL.path == context.reservationURL.path,
              let reserved = permit["fixture_launches_reserved"] as? Int, reserved == 1,
              let issued = permit["issued_monotonic_ns"] as? UInt64,
              let deadline = permit["deadline_monotonic_ns"] as? UInt64,
              issued <= now, now < deadline,
              let cancelled = permit["cancelled"] as? Bool, !cancelled,
              let permittedCancellationPath = permit["cancellation_request_path"] as? String,
              URL(fileURLWithPath: permittedCancellationPath).standardizedFileURL.path == context.cancellationURL.path,
              let permittedGatePath = permit["launch_gate_path"] as? String,
              URL(fileURLWithPath: permittedGatePath).standardizedFileURL.path == context.launchGateURL.path else {
            throw BridgeError.invalidArguments
        }
        let reservationData = try Data(contentsOf: context.reservationURL, options: .mappedIfSafe)
        guard reservationData.count <= 16_384,
              let reservation = try JSONSerialization.jsonObject(with: reservationData) as? [String: Any],
              reservation["schema"] as? String == "vip-c03-launch-reservation-v1",
              reservation["reservation_id"] as? String == reservationID,
              reservation["run_token"] as? String == context.runToken,
              reservation["candidate_sha"] as? String == context.candidateSHA,
              reservation["test_binary_sha256"] as? String == context.testBinarySHA256,
              reservation["launches_reserved"] as? Int == 1,
              reservation["launches_started"] as? Int == expectedLaunchesStarted,
              let command = reservation["command"] as? [String],
              command.contains("-only-testing:\(context.testIdentity)") else {
            throw BridgeError.invalidArguments
        }
    }

    private static func markReservedLaunchStarted(_ context: Context) throws {
        let permitData = try Data(contentsOf: context.permitURL, options: .mappedIfSafe)
        guard let permit = try JSONSerialization.jsonObject(with: permitData) as? [String: Any],
              let reservationID = permit["reservation_id"] as? String else {
            throw BridgeError.invalidArguments
        }
        let reservationData = try Data(contentsOf: context.reservationURL, options: .mappedIfSafe)
        guard var reservation = try JSONSerialization.jsonObject(with: reservationData) as? [String: Any],
              reservation["schema"] as? String == "vip-c03-launch-reservation-v1",
              reservation["reservation_id"] as? String == reservationID,
              reservation["run_token"] as? String == context.runToken,
              reservation["launches_reserved"] as? Int == 1,
              reservation["launches_started"] as? Int == 0 else {
            throw BridgeError.invalidArguments
        }
        reservation["launches_started"] = 1
        let updated = try JSONSerialization.data(withJSONObject: reservation, options: [.sortedKeys])
        let fd = Darwin.open(context.reservationURL.path, O_WRONLY | O_TRUNC)
        guard fd >= 0 else { throw BridgeError.invalidArguments }
        let wroteAll = updated.withUnsafeBytes { bytes -> Bool in
            guard let base = bytes.baseAddress else { return updated.isEmpty }
            var offset = 0
            while offset < bytes.count {
                let amount = Darwin.write(fd, base.advanced(by: offset), bytes.count - offset)
                if amount <= 0 { return false }
                offset += amount
            }
            return true
        }
        let synced = Darwin.fsync(fd)
        _ = Darwin.close(fd)
        guard wroteAll, synced == 0 else { throw BridgeError.invalidArguments }
    }

    /// Shared by the real diagnostic entrypoint and inert admission tests. The permit
    /// is revalidated after lease wait while holding the same gate as cancellation.
    static func admit(context: Context, now: () -> UInt64 = { DispatchTime.now().uptimeNanoseconds },
                      waitForLease: () -> Bool, isCancelled: () -> Bool,
                      launch: () throws -> Void) throws -> Bool {
        try validate(context, now: now())
        let claimURL = URL(fileURLWithPath: context.permitURL.path + ".consumed")
        let claimFD = Darwin.open(claimURL.path, O_WRONLY | O_CREAT | O_EXCL, S_IRUSR | S_IWUSR)
        guard claimFD >= 0 else { throw BridgeError.invalidArguments }
        let claim = Data("consumed\n".utf8)
        let written = claim.withUnsafeBytes { bytes in Darwin.write(claimFD, bytes.baseAddress, bytes.count) }
        let synced = Darwin.fsync(claimFD)
        _ = Darwin.close(claimFD)
        guard written == claim.count, synced == 0 else { throw BridgeError.invalidArguments }
        guard waitForLease() else { return false }

        let fd = Darwin.open(context.launchGateURL.path, O_RDWR)
        guard fd >= 0 else { throw BridgeError.invalidArguments }
        guard Darwin.lockf(fd, F_LOCK, 0) == 0 else {
            _ = Darwin.close(fd)
            throw BridgeError.invalidArguments
        }
        defer {
            _ = Darwin.lockf(fd, F_ULOCK, 0)
            _ = Darwin.close(fd)
        }
        try validate(context, now: now())
        guard !isCancelled() else { return false }
        try markReservedLaunchStarted(context)
        try validate(context, now: now(), launchesStarted: 1)
        guard !isCancelled() else { return false }
        try launch()
        return true
    }
}

private final class AdmissionTestClock {
    var now: UInt64 = 500
}

private final class AdmissionTestFiles {
    let directory = FileManager.default.temporaryDirectory
        .appendingPathComponent("vip-c03-admission-test-\(UUID().uuidString)", isDirectory: true)
    let runToken = "00000000-0000-4000-8000-000000000001"
    let candidateSHA = String(repeating: "a", count: 40)
    let binarySHA = String(repeating: "b", count: 64)
    let reservationID = "00000000-0000-4000-8000-000000000002"
    var permit: [String: Any] = [:]
    var reservation: [String: Any] = [:]

    var permitURL: URL { directory.appendingPathComponent("permit.json") }
    var reservationURL: URL { directory.appendingPathComponent("reservation.json") }
    var cancellationURL: URL { directory.appendingPathComponent("cancel.json") }
    var gateURL: URL { directory.appendingPathComponent("launch-gate") }

    init() throws {
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        _ = FileManager.default.createFile(atPath: gateURL.path, contents: Data(),
                                           attributes: [.posixPermissions: 0o600])
        reservation = [
            "schema": "vip-c03-launch-reservation-v1", "reservation_id": reservationID,
            "run_token": runToken, "candidate_sha": candidateSHA,
            "test_binary_sha256": binarySHA, "launches_reserved": 1,
            "launches_started": 0,
            "command": ["xctest", "-only-testing:\(PhysicalReadDiagnosticAdmission.testIdentity)"],
            "created_monotonic_ns": 100,
        ]
        permit = [
            "schema": PhysicalReadDiagnosticAdmission.schema, "run_token": runToken,
            "test_identity": PhysicalReadDiagnosticAdmission.testIdentity,
            "candidate_sha": candidateSHA, "test_binary_sha256": binarySHA,
            "reservation_id": reservationID, "reservation_path": reservationURL.path,
            "fixture_launches_reserved": 1, "issued_monotonic_ns": 100,
            "deadline_monotonic_ns": 1_000, "cancelled": false,
            "cancellation_request_path": cancellationURL.path, "launch_gate_path": gateURL.path,
        ]
        try writeReservation()
        try writePermit()
    }

    deinit { try? FileManager.default.removeItem(at: directory) }

    var context: PhysicalReadDiagnosticAdmission.Context {
        PhysicalReadDiagnosticAdmission.Context(
            permitURL: permitURL, reservationURL: reservationURL,
            cancellationURL: cancellationURL, launchGateURL: gateURL,
            runToken: runToken, candidateSHA: candidateSHA,
            testBinarySHA256: binarySHA, testIdentity: PhysicalReadDiagnosticAdmission.testIdentity)
    }

    func writePermit() throws {
        try JSONSerialization.data(withJSONObject: permit, options: [.sortedKeys]).write(to: permitURL)
    }

    func writeReservation() throws {
        try JSONSerialization.data(withJSONObject: reservation, options: [.sortedKeys]).write(to: reservationURL)
    }
}

/// These inert tests exercise exactly the admission function used by the physical
/// diagnostic, while the launch closure only increments a counter.
final class PhysicalReadDiagnosticAdmissionTests: XCTestCase {
    private func assertNoPhysicalStart(_ files: AdmissionTestFiles, clock: AdmissionTestClock,
                                       waitForLease: () -> Bool = { true },
                                       isCancelled: () -> Bool = { false }) {
        var attempts = 0
        let result = try? PhysicalReadDiagnosticAdmission.admit(
            context: files.context, now: { clock.now }, waitForLease: waitForLease,
            isCancelled: isCancelled) { attempts += 1 }
        XCTAssertNotEqual(result, true)
        XCTAssertEqual(attempts, 0)
    }

    func testMissingPermitHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        try FileManager.default.removeItem(at: files.permitURL)
        assertNoPhysicalStart(files, clock: AdmissionTestClock())
    }

    func testMalformedPermitHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        try Data("not-json".utf8).write(to: files.permitURL)
        assertNoPhysicalStart(files, clock: AdmissionTestClock())
    }

    func testMismatchedDurableReservationHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        files.permit["reservation_id"] = "00000000-0000-4000-8000-000000000099"
        try files.writePermit()
        assertNoPhysicalStart(files, clock: AdmissionTestClock())
    }

    func testPermitExpiredBeforeAdmissionHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        let clock = AdmissionTestClock(); clock.now = 1_000
        assertNoPhysicalStart(files, clock: clock)
    }

    func testPermitExpiredWhileWaitingForFixtureLeaseHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        let clock = AdmissionTestClock()
        assertNoPhysicalStart(files, clock: clock, waitForLease: { clock.now = 1_000; return true })
    }

    func testCancelledPermitHasZeroPhysicalStartAttempts() throws {
        let cancelledPermit = try AdmissionTestFiles()
        cancelledPermit.permit["cancelled"] = true
        try cancelledPermit.writePermit()
        assertNoPhysicalStart(cancelledPermit, clock: AdmissionTestClock())

        let files = try AdmissionTestFiles()
        let clock = AdmissionTestClock()
        var waitedForLease = false
        var cancellationChecks = 0
        assertNoPhysicalStart(files, clock: clock,
                              waitForLease: { waitedForLease = true; return true },
                              isCancelled: {
                                  XCTAssertTrue(waitedForLease)
                                  cancellationChecks += 1
                                  return cancellationChecks == 2
                              })
    }

    func testPreviouslyConsumedPermitHasZeroPhysicalStartAttempts() throws {
        let files = try AdmissionTestFiles()
        let consumedURL = URL(fileURLWithPath: files.permitURL.path + ".consumed")
        _ = FileManager.default.createFile(atPath: consumedURL.path, contents: Data("consumed\n".utf8))
        assertNoPhysicalStart(files, clock: AdmissionTestClock())
    }

    func testValidMatchingPermitHasExactlyOneMockedPhysicalStartAttempt() throws {
        let files = try AdmissionTestFiles()
        let clock = AdmissionTestClock()
        var attempts = 0
        let started = try PhysicalReadDiagnosticAdmission.admit(
            context: files.context, now: { clock.now }, waitForLease: { true },
            isCancelled: { false }) { attempts += 1 }
        XCTAssertTrue(started)
        XCTAssertEqual(attempts, 1)
        let updatedReservation = try JSONSerialization.jsonObject(with: Data(contentsOf: files.reservationURL)) as? [String: Any]
        XCTAssertEqual(updatedReservation?["launches_started"] as? Int, 1)
    }
}

/// Direct observations are child-authored readiness/PID/request records, controller call
/// records, Process.isRunning and the search caller unwinding. Pipe closure itself is
/// NOT_OBSERVED through this API.
private final class ForwardingProcessController: BridgeChildController, @unchecked Sendable {
    enum Event: Equatable {
        case childCreated(UUID)
        case lifecycleInstallBarrierEntered(UUID)
        case lifecycleInstallBarrierReleased(UUID)
        case requestSubmitted(UUID, String)
        case readEntered(UUID)
        case readReturned(UUID)
        case readInterrupted(UUID, String)
        case interruptRequested(UUID)
        case cleanupRequested(UUID)
        case cleanupReportedRetired(UUID, Bool)
    }

    private let physical = ProcessBridgeChildController()
    private let lock = NSLock()
    private var storedEvents: [Event] = []
    private var generations: [UUID] = []
    private var launchAttempts = 0
    private let maximumLaunchAttempts: Int
    private var holdNextInstallation = false
    private let childCreated = DispatchSemaphore(value: 0)
    private let allowLifecycleInstall = DispatchSemaphore(value: 0)
    private let evidence: QualificationEvidence
    private let recordsDiagnosticClock: Bool

    init(evidence: QualificationEvidence, maximumLaunchAttempts: Int = 1, recordsDiagnosticClock: Bool = false) {
        self.evidence = evidence
        self.maximumLaunchAttempts = maximumLaunchAttempts
        self.recordsDiagnosticClock = recordsDiagnosticClock
    }

    var isRunning: Bool { physical.isRunning }
    var events: [Event] { lock.lock(); defer { lock.unlock() }; return storedEvents }
    var launchedGenerations: [UUID] { lock.lock(); defer { lock.unlock() }; return generations }
    var attempts: Int { lock.lock(); defer { lock.unlock() }; return launchAttempts }

    func holdNextLifecycleInstallation() {
        lock.lock(); holdNextInstallation = true; lock.unlock()
    }

    func waitForChildCreation(timeout: TimeInterval = 5) -> Bool {
        childCreated.wait(timeout: .now() + timeout) == .success
    }

    func releaseLifecycleInstallation() { allowLifecycleInstall.signal() }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock()
        launchAttempts += 1
        let withinCaseBudget = launchAttempts <= maximumLaunchAttempts
        lock.unlock()
        evidence.recordController("launch_guard_checked", generation: generation,
                                  result: withinCaseBudget ? "allowed" : "denied")
        guard withinCaseBudget else { throw BridgeError.lifecycleUnresolved }

        // Echo the bridge-assigned generation from the child so PID records are attributed directly.
        let childConfiguration = BridgeLaunchConfiguration(
            executable: configuration.executable,
            arguments: configuration.arguments + [generation.uuidString],
            environment: configuration.environment
        )
        let started = try physical.start(configuration: childConfiguration, generation: generation)
        record(.childCreated(started), evidenceKind: "child_created")
        lock.lock(); generations.append(started)
        let shouldHold = holdNextInstallation
        holdNextInstallation = false
        lock.unlock()

        if shouldHold {
            record(.lifecycleInstallBarrierEntered(started), evidenceKind: "lifecycle_install_barrier_entered")
            childCreated.signal()
            guard allowLifecycleInstall.wait(timeout: .now() + 5) == .success else {
                throw BridgeError.drainTimedOut
            }
            record(.lifecycleInstallBarrierReleased(started), evidenceKind: "lifecycle_install_barrier_released")
        }
        return started
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let object = try JSONSerialization.jsonObject(with: request) as? [String: Any]
        let requestID = object?["request_id"] as? String ?? "NOT_OBSERVED"
        try physical.writeRequest(request, generation: generation)
        record(.requestSubmitted(generation, requestID), evidenceKind: "request_submitted", requestID: requestID)
    }

    func readChunk(generation: UUID) throws -> Data {
        if recordsDiagnosticClock { evidence.recordDiagnostic("controller_read_entry", generation: generation) }
        record(.readEntered(generation), evidenceKind: "read_entered")
        do {
            let chunk = try physical.readChunk(generation: generation)
            if recordsDiagnosticClock { evidence.recordDiagnostic("controller_read_return", generation: generation, detail: chunk.isEmpty ? "empty" : "data") }
            record(.readReturned(generation), evidenceKind: "read_returned", result: chunk.isEmpty ? "empty" : "data")
            return chunk
        } catch {
            if recordsDiagnosticClock { evidence.recordDiagnostic("controller_read_return", generation: generation, detail: "error:\(type(of: error))") }
            record(.readInterrupted(generation, String(describing: error)), evidenceKind: "read_interrupted",
                   result: String(describing: error))
            throw error
        }
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        guard let generation else { return false }
        if recordsDiagnosticClock { evidence.recordDiagnostic("controller_interruption", generation: generation) }
        record(.interruptRequested(generation), evidenceKind: "interrupt_requested")
        let retired = physical.interruptAndWait(timeout: timeout, generation: generation)
        if recordsDiagnosticClock { evidence.recordDiagnostic("controller_interruption_retirement_result", generation: generation, detail: retired ? "retired" : "not_retired") }
        evidence.recordController("interrupt_returned", generation: generation, result: retired ? "true" : "false")
        return retired
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        guard let generation else { return false }
        if recordsDiagnosticClock { evidence.recordDiagnostic("controller_retirement_attempt", generation: generation) }
        record(.cleanupRequested(generation), evidenceKind: "cleanup_requested")
        let retired = physical.cleanupAfterExit(generation: generation)
        if recordsDiagnosticClock { evidence.recordDiagnostic("controller_retirement_result", generation: generation, detail: retired ? "retired" : "not_retired") }
        record(.cleanupReportedRetired(generation, retired), evidenceKind: "cleanup_reported_retired",
               result: retired ? "true" : "false")
        return retired
    }

    private func record(_ event: Event, evidenceKind: String, requestID: String? = nil, result: String? = nil) {
        lock.lock(); storedEvents.append(event); lock.unlock()
        let generation: UUID
        switch event {
        case .childCreated(let id), .lifecycleInstallBarrierEntered(let id), .lifecycleInstallBarrierReleased(let id),
             .requestSubmitted(let id, _), .readEntered(let id), .readReturned(let id), .readInterrupted(let id, _),
             .interruptRequested(let id), .cleanupRequested(let id), .cleanupReportedRetired(let id, _): generation = id
        }
        evidence.recordController(evidenceKind, generation: generation,
                                  requestID: requestID ?? { if case let .requestSubmitted(_, id) = event { return id }; return nil }(),
                                  result: result)
    }
}

final class BridgeProcessQualificationTests: XCTestCase {
    // Per-test guards allow one physical start, or two for restart. The seven-start total
    // across six independently invoked XCTest cases is enforced by the external controller.
    private static let fixtureLease = DispatchSemaphore(value: 1)

    /// Child-owned alarm bounds a fixture that remains alive if a caller stalls; it is not
    /// evidence that the bridge observed exit or retired any pipe resource.
    private let fixture = #"""
    import json, os, signal, sys, time
    signal.alarm(18)
    evidence_path = sys.argv[2]
    def record(event, **fields):
        payload = {"event": event, "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
                   "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
                   "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
                   "forwarding_retirement": "NOT_OBSERVED", **fields}
        if event == "ready":
            payload["child_readiness"] = "OBSERVED"
            payload["child_pid"] = fields.get("pid", "NOT_OBSERVED")
        if event == "request_consumed":
            payload["child_pid"] = fields.get("pid", "NOT_OBSERVED")
            payload["request_id_consumption"] = fields.get("request_id", "NOT_OBSERVED")
        fd = os.open(evidence_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, (json.dumps(payload, sort_keys=True) + "\n").encode())
        finally:
            os.close(fd)
    mode = sys.argv[1]
    generation = sys.argv[3]
    record("ready", pid=os.getpid(), generation=generation)
    if mode == "exit-after-delay":
        time.sleep(1)
        sys.exit(0)
    for line in sys.stdin:
        request = json.loads(line)
        record("request_consumed", pid=os.getpid(), generation=generation, request_id=request.get("request_id"))
        if mode == "block":
            while True:
                time.sleep(1)
        if mode == "exit-after-request":
            sys.exit(0)
        operation = request["operation"]
        result = {"status": "OK", "operation": operation, "candidates": []}
        response = {"protocol_version": 1, "request_id": request["request_id"], "status": "OK", "result": result}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    """#

    /// Separate clocked fixture for EX-078; existing six qualification oracles retain their fixture unchanged.
    private let physicalReadDiagnosticFixture = #"""
    import json, os, signal, sys, time
    evidence_path = sys.argv[2]
    generation = sys.argv[3]
    def record(event, **fields):
        payload = {"event": event, "generation": generation, "monotonic_ns": time.monotonic_ns(), **fields}
        fd = os.open(evidence_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, (json.dumps(payload, sort_keys=True) + "\n").encode())
        finally:
            os.close(fd)
    def alarm_fired(_signal, _frame):
        # Instrumentation performs one private append and self-signal before default SIGALRM termination.
        record("alarm_fired")
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGALRM)
    signal.signal(signal.SIGALRM, alarm_fired)
    signal.alarm(18)
    record("fixture_ready", pid=os.getpid())
    mode = sys.argv[1]
    for line in sys.stdin:
        request = json.loads(line)
        record("request_consumed", request_id=request.get("request_id"), pid=os.getpid())
        if mode == "block-until-alarm":
            while True:
                time.sleep(1)
        if mode == "respond":
            response = {"protocol_version": 1, "request_id": request["request_id"], "status": "OK",
                        "result": {"status": "OK", "operation": request["operation"], "candidates": []}}
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
            record("response_flushed", request_id=request.get("request_id"))
    """#

    private func physicalReadDiagnosticConfiguration(_ mode: String, evidence: QualificationEvidence) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", physicalReadDiagnosticFixture, mode, evidence.childFile.path],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
    }

    private func configuration(_ mode: String, evidence: QualificationEvidence) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", fixture, mode, evidence.childFile.path],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
    }

    private func evidence() throws -> QualificationEvidence { try QualificationEvidence() }

    private func acquireFixtureLease(file: StaticString = #filePath, line: UInt = #line) -> Bool {
        let acquired = Self.fixtureLease.wait(timeout: .now() + 5) == .success
        XCTAssertTrue(acquired, "Timed out waiting for the single-child fixture lease.", file: file, line: line)
        return acquired
    }

    private func waitUntil(_ predicate: () -> Bool, timeout: TimeInterval = 5) -> Bool {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if predicate() { return true }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return predicate()
    }

    private func waitForCancellation(_ receipt: PhysicalReadCancellationReceipt, generation: UUID,
                                     timeout: TimeInterval) -> PhysicalReadCancellationReceipt.Request? {
        let deadline = Date(timeIntervalSinceNow: min(2, timeout))
        while Date() < deadline {
            if let request = receipt.acceptRequest(expectedGeneration: generation) { return request }
            Thread.sleep(forTimeInterval: 0.05)
        }
        return receipt.acceptRequest(expectedGeneration: generation)
    }

    private func retireExitedChild(_ controller: ForwardingProcessController, generation: UUID,
                                   timeout: TimeInterval = 5) -> Bool {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if controller.cleanupAfterExit(generation: generation) { return true }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return false
    }

    private func waitForSubmittedRequestID(_ controller: ForwardingProcessController, generation: UUID,
                                           timeout: TimeInterval = 5) -> String? {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if let requestID = controller.events.compactMap({ event -> String? in
                if case let .requestSubmitted(id, value) = event, id == generation { return value }
                return nil
            }).first { return requestID }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return controller.events.compactMap { event -> String? in
            if case let .requestSubmitted(id, value) = event, id == generation { return value }
            return nil
        }.first
    }

    private func assertEvidenceIsRestricted(_ evidence: QualificationEvidence, file: StaticString = #filePath, line: UInt = #line) {
        let directoryMode = (try? FileManager.default.attributesOfItem(atPath: evidence.directory.path)[.posixPermissions] as? NSNumber)?.intValue
        XCTAssertEqual(directoryMode.map { $0 & 0o777 }, 0o700, file: file, line: line)
        for url in [evidence.childFile, evidence.controllerFile] where FileManager.default.fileExists(atPath: url.path) {
            let mode = (try? FileManager.default.attributesOfItem(atPath: url.path)[.posixPermissions] as? NSNumber)?.intValue
            XCTAssertEqual(mode.map { $0 & 0o777 }, 0o600, file: file, line: line)
        }
    }

    func testStartupStopOverlapBetweenPhysicalChildCreationAndLifecycleInstallation() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { controller.releaseLifecycleInstallation(); _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        controller.holdNextLifecycleInstallation()
        let startupConfiguration = configuration("idle", evidence: evidence)
        let started = expectation(description: "startup rejects installation and retires its pending generation")
        DispatchQueue.global().async {
            defer { started.fulfill() }
            do {
                try bridge.start(configuration: startupConfiguration)
                XCTFail("Startup must reject installing after stop intent was recorded.")
            } catch { }
        }

        XCTAssertTrue(controller.waitForChildCreation(), "Physical child creation precedes the held lifecycle-install barrier.")
        let actualGeneration = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierEntered(actualGeneration)))
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "A concurrent stop records intent but cannot retire a startup-owned pending generation.")
        XCTAssertFalse(controller.events.contains(.interruptRequested(actualGeneration)))
        XCTAssertFalse(controller.events.contains(.cleanupReportedRetired(actualGeneration, true)))

        controller.releaseLifecycleInstallation()
        wait(for: [started], timeout: 5)
        XCTAssertTrue(waitUntil { controller.events.contains(.cleanupReportedRetired(actualGeneration, true)) })
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierReleased(actualGeneration)))
        XCTAssertFalse(controller.isRunning)
        XCTAssertEqual(bridge.stop(), .stopped, "A confirmed later shutdown observes the startup owner's completed retirement.")
        XCTAssertEqual(controller.launchedGenerations.count, 1)
        XCTAssertLessThanOrEqual(controller.attempts, 1)
        XCTAssertTrue(evidence.childEvidence().contains { $0["event"] as? String == "ready" && $0["child_readiness"] as? String == "OBSERVED" && $0["child_pid"] is Int })
    }

    func testBlockedChildIOIsInterruptedAndSearchCallerUnwinds() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.1, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("block", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        let finished = expectation(description: "blocked read caller unwinds after interruption")
        DispatchQueue.global().async {
            defer { finished.fulfill() }
            do { _ = try bridge.search(query: "blocked", topK: 1); XCTFail("Blocked exchange must fail after interruption.") }
            catch { }
        }
        let submittedRequestID = try XCTUnwrap(waitForSubmittedRequestID(controller, generation: generation))
        XCTAssertNotEqual(submittedRequestID, "NOT_OBSERVED")
        XCTAssertTrue(waitUntil {
            evidence.childEvidence().contains {
                $0["event"] as? String == "request_consumed" &&
                $0["generation"] as? String == generation.uuidString &&
                $0["request_id"] as? String == submittedRequestID
            }
        }, "Child-authored consumption must match the submitted generation and request before stop.")
        XCTAssertTrue(controller.events.contains(.readEntered(generation)), "Controller entered its blocking read before stop.")
        XCTAssertTrue(evidence.controllerEvidence().contains {
            $0["kind"] as? String == "read_entered" && $0["generation"] as? String == generation.uuidString
        })
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        wait(for: [finished], timeout: 5)
        XCTAssertTrue(controller.events.contains(.interruptRequested(generation)))
        XCTAssertFalse(controller.isRunning)
        let events = controller.events
        XCTAssertTrue(events.contains(.readEntered(generation)))
        XCTAssertTrue(events.contains { if case .readReturned(generation) = $0 { return true }; return false } ||
                      events.contains { if case .readInterrupted(generation, _) = $0 { return true }; return false })
        XCTAssertTrue(events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertTrue(evidence.controllerEvidence().contains { $0["kind"] as? String == "interrupt_returned" })
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("exit-after-request", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        let invocationID = UUID().uuidString
        evidence.recordInvocationStarted(invocationID: invocationID, generation: generation)
        var observedError: BridgeError?
        do { _ = try bridge.search(query: "exit", topK: 1); XCTFail("Child exit after submit must fail the exchange.") }
        catch let error as BridgeError { observedError = error }
        catch { XCTFail("Expected typed BridgeError; received \(error).") }
        guard case .transportUncertain = observedError else { XCTFail("Expected typed transportUncertain, received \(String(describing: observedError))."); return }
        XCTAssertTrue(waitUntil { !controller.isRunning }, "Direct observation: Process.isRunning became false.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation), "Controller reports exact-generation resource retirement.")
        XCTAssertFalse(controller.isRunning)
        let submitted = try XCTUnwrap(controller.events.compactMap { event -> String? in
            if case let .requestSubmitted(id, requestID) = event, id == generation { return requestID }
            return nil
        }.first)
        XCTAssertNotEqual(submitted, "NOT_OBSERVED")
        XCTAssertTrue(evidence.childEvidence().contains { $0["event"] as? String == "request_consumed" && $0["request_id"] as? String == submitted })
        let consumedRecords = evidence.childEvidence().filter {
            $0["event"] as? String == "request_consumed" &&
            $0["generation"] as? String == generation.uuidString &&
            $0["request_id"] as? String == submitted
        }
        XCTAssertEqual(consumedRecords.count, 1)
        evidence.recordJoinedError(invocationID: invocationID, generation: generation, requestID: submitted,
                                   errorType: "BridgeError.transportUncertain")
        let joinedOutcomes = evidence.controllerEvidence().filter { $0["kind"] as? String == "invocation_error_outcome" }
        let invocationStarts = evidence.controllerEvidence().filter { $0["kind"] as? String == "invocation_started" }
        XCTAssertEqual(invocationStarts.count, 1)
        XCTAssertEqual(invocationStarts.first?["invocation_id"] as? String, invocationID)
        XCTAssertEqual(invocationStarts.first?["generation"] as? String, generation.uuidString)
        XCTAssertEqual(joinedOutcomes.count, 1)
        XCTAssertEqual(joinedOutcomes.first?["invocation_id"] as? String, invocationID)
        XCTAssertEqual(joinedOutcomes.first?["generation"] as? String, generation.uuidString)
        XCTAssertEqual(joinedOutcomes.first?["request_id"] as? String, submitted)
        XCTAssertEqual(joinedOutcomes.first?["error_type"] as? String, "BridgeError.transportUncertain")
        XCTAssertEqual(joinedOutcomes.first?["result"] as? String, "returned_to_same_invocation")
        XCTAssertEqual(controller.events.filter { if case let .requestSubmitted(id, _) = $0 { return id == generation }; return false }.count, 1)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("exit-after-delay", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertTrue(waitUntil { evidence.childEvidence().contains { $0["event"] as? String == "ready" } })
        let wrongGeneration = UUID()
        XCTAssertTrue(controller.isRunning, "The matching child is alive during the wrong-generation rejection.")
        XCTAssertFalse(controller.cleanupAfterExit(generation: wrongGeneration))
        XCTAssertTrue(controller.isRunning)
        XCTAssertTrue(waitUntil { !controller.isRunning }, "Matching child exits on its bounded fixture timer.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation))
        XCTAssertFalse(controller.isRunning)
        XCTAssertNotEqual(generation, wrongGeneration)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(wrongGeneration, false)))
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    @MainActor
    func testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        var model: DiscoveryModel? = DiscoveryModel(bridge: bridge)
        weak var weakModel = model
        XCTAssertNotNil(model)
        try bridge.start(configuration: configuration("idle", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        model = nil
        XCTAssertNil(weakModel, "Weak reference confirms DiscoveryModel was released before observing deinit shutdown.")
        XCTAssertTrue(waitUntil { controller.events.contains(.interruptRequested(generation)) })
        XCTAssertFalse(controller.isRunning)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, maximumLaunchAttempts: 2)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("respond", evidence: evidence))
        let first = try XCTUnwrap(controller.launchedGenerations.first)
        _ = try bridge.search(query: "first", topK: 1)
        try bridge.start(configuration: configuration("respond-changed", evidence: evidence))
        let generations = controller.launchedGenerations
        XCTAssertEqual(generations.count, 2)
        let second = generations[1]
        XCTAssertNotEqual(first, second, "Replacement starts a distinct generation.")
        let secondResponse = try bridge.search(query: "second", topK: 1)
        XCTAssertFalse(secondResponse.isEmpty, "Generation B completed a successful exchange.")
        let events = controller.events
        let interruptionIndex = try XCTUnwrap(events.firstIndex(of: .interruptRequested(first)))
        let retirementIndex = try XCTUnwrap(events.firstIndex(of: .cleanupReportedRetired(first, true)))
        let secondCreationIndex = try XCTUnwrap(events.firstIndex(of: .childCreated(second)))
        XCTAssertLessThan(interruptionIndex, retirementIndex)
        XCTAssertLessThan(retirementIndex, secondCreationIndex,
                          "Controller reported prior-generation retirement before second child creation.")
        XCTAssertTrue(controller.isRunning)
        let consumedIDs = Set(evidence.childEvidence().compactMap { $0["request_id"] as? String })
        let submittedIDs = Set(events.compactMap { event -> String? in
            if case let .requestSubmitted(_, requestID) = event { return requestID }
            return nil
        })
        XCTAssertEqual(submittedIDs.count, 2)
        XCTAssertEqual(consumedIDs.intersection(submittedIDs), submittedIDs)
        let readyRecords = evidence.childEvidence().filter { $0["event"] as? String == "ready" }
        XCTAssertEqual(readyRecords.count, 2)
        let firstReady = try XCTUnwrap(readyRecords.first { $0["generation"] as? String == first.uuidString })
        let secondReady = try XCTUnwrap(readyRecords.first { $0["generation"] as? String == second.uuidString })
        let firstPID = try XCTUnwrap(firstReady["pid"] as? Int)
        let secondPID = try XCTUnwrap(secondReady["pid"] as? Int)
        XCTAssertGreaterThan(firstPID, 0)
        XCTAssertGreaterThan(secondPID, 0)
        XCTAssertNotEqual(first, second, "PID observations are attributed to distinct generation IDs.")
        let pidInequality = firstPID == secondPID ? "NOT_ESTABLISHED" : "OBSERVED"
        evidence.recordPIDComparison(firstGeneration: first, firstPID: firstPID,
                                     secondGeneration: second, secondPID: secondPID,
                                     inequality: pidInequality)
        if pidInequality == "OBSERVED" {
            XCTAssertNotEqual(firstPID, secondPID)
        }
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(controller.isRunning)
        XCTAssertLessThanOrEqual(controller.attempts, 2)
    }

    func testPhysicalReadDiagnosticUsesRunScopedSingleGenerationCancellation() throws {
        let environment = ProcessInfo.processInfo.environment
        let admissionContext = try PhysicalReadDiagnosticAdmission.context(environment: environment)
        let receipt = try PhysicalReadCancellationReceipt(environment: environment)
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, maximumLaunchAttempts: 1,
                                                    recordsDiagnosticClock: true)
        let bridge = PythonBridge(controller: controller, operationTimeout: 30, childExitTimeout: 2)
        var fixtureLeaseAcquired = false
        defer { if fixtureLeaseAcquired { Self.fixtureLease.signal() } }
        var lifecycleOwnerInvoked = false
        defer {
            if !lifecycleOwnerInvoked && !controller.launchedGenerations.isEmpty {
                let fallbackDisposition = bridge.stop()
                receipt.record("unattributed_containment_stop", generation: controller.launchedGenerations[0],
                               detail: String(describing: fallbackDisposition))
            }
            XCTAssertTrue(receipt.isDurable, "The configured append-only receipt must exist and remain writable.")
            assertEvidenceIsRestricted(evidence)
        }

        let started = try PhysicalReadDiagnosticAdmission.admit(
            context: admissionContext,
            waitForLease: {
                fixtureLeaseAcquired = acquireFixtureLease()
                return fixtureLeaseAcquired
            },
            isCancelled: { receipt.cancellationBeforeLaunch() }) {
                try bridge.start(configuration: physicalReadDiagnosticConfiguration("block-until-alarm", evidence: evidence))
            }
        if !started {
            if fixtureLeaseAcquired {
                XCTAssertTrue(receipt.isDurable, "Prelaunch cancellation receipt must be durable.")
                throw XCTSkip("Run-token cancellation or expired admission closed before physical launch.")
            }
            return
        }
        let first = try XCTUnwrap(controller.launchedGenerations.first)
        receipt.record("generation_started", generation: first)
        let firstSearchFinished = DispatchSemaphore(value: 0)
        let firstOutcome = DiagnosticOutcome()
        DispatchQueue.global().async {
            defer { firstSearchFinished.signal() }
            do {
                _ = try bridge.search(query: "physical-read-diagnostic", topK: 1)
                firstOutcome.record(success: true)
            } catch {
                firstOutcome.record(success: false)
            }
        }
        XCTAssertTrue(waitUntil {
            evidence.childEvidence().contains {
                $0["event"] as? String == "fixture_ready" && $0["generation"] as? String == first.uuidString
            }
        })
        let submittedID = try XCTUnwrap(waitForSubmittedRequestID(controller, generation: first))
        receipt.record("bridge_request_submitted", generation: first, detail: submittedID)
        XCTAssertTrue(waitUntil {
            evidence.childEvidence().contains { $0["event"] as? String == "request_consumed" && $0["generation"] as? String == first.uuidString && $0["request_id"] as? String == submittedID }
        })
        XCTAssertTrue(waitUntil { controller.events.contains(.readEntered(first)) })

        // Five seconds classifies the exchange as delayed; it does not authorize an early interrupt.
        let responseThresholdReached = !waitUntil {
            evidence.childEvidence().contains { $0["event"] as? String == "response_flushed" && $0["request_id"] as? String == submittedID }
        }
        evidence.recordDiagnostic("five_second_response_discriminator", generation: first,
                                  requestID: submittedID, detail: responseThresholdReached ? "delayed" : "within_threshold")
        XCTAssertTrue(responseThresholdReached, "The blocked fixture should exceed the diagnostic-only five-second threshold.")

        // The five-second threshold is diagnostic only. Keep the generation in flight
        // until its 18-second child alarm has been observed.
        let readyNS = evidence.childEvidence().first { $0["event"] as? String == "fixture_ready" && $0["generation"] as? String == first.uuidString }?["monotonic_ns"] as? UInt64
        let elapsedSinceReady = readyNS.map { Double(DispatchTime.now().uptimeNanoseconds - $0) / 1_000_000_000 } ?? 0
        let remainingAlarmWindow = max(0.1, min(18.5, 18.5 - elapsedSinceReady))
        XCTAssertTrue(waitUntil({
            evidence.childEvidence().contains { $0["event"] as? String == "alarm_fired" && $0["generation"] as? String == first.uuidString }
        }, timeout: remainingAlarmWindow), "The child-owned alarm must be observed within the bounded first generation.")
        receipt.record("fixture_alarm_observed", generation: first)
        receipt.record("process_state_observed", generation: first,
                       detail: controller.isRunning ? "running_after_alarm" : "not_running_after_alarm")
        evidence.recordDiagnostic("process_state_sample", generation: first, detail: controller.isRunning ? "running_after_alarm" : "not_running_after_alarm")

        // The external supervisor request is only accepted when both token and
        // generation match. Never directly interrupt the fixture/controller here.
        let cancellation = waitForCancellation(receipt, generation: first, timeout: 2)
        let request = try XCTUnwrap(cancellation, "Expected one run-token and exact-generation cancellation request.")
        receipt.recordStopInvoked(request)
        lifecycleOwnerInvoked = true
        let disposition = bridge.stop()
        receipt.recordStopReturned(request, disposition: disposition)
        let firstSearchReturned = firstSearchFinished.wait(timeout: .now() + 3) == .success
        receipt.record("search_invocation_returned", generation: first, request: request.request,
                       detail: firstSearchReturned ? (firstOutcome.success == true ? "success" : "error") : "not_observed")
        XCTAssertTrue(firstSearchReturned, "The same-generation search caller must unwind within the bounded wait.")
        XCTAssertFalse(controller.isRunning)
        receipt.record("process_state_observed", generation: first,
                       request: request.request, detail: controller.isRunning ? "running" : "not_running")
        let firstRetired = controller.events.contains(.cleanupReportedRetired(first, true))
        if controller.events.contains(.interruptRequested(first)) {
            receipt.record("controller_interrupt_requested", generation: first, request: request.request)
        }
        if controller.events.contains(.cleanupRequested(first)) {
            receipt.record("controller_cleanup_requested", generation: first, request: request.request)
        }
        if controller.events.contains(.cleanupReportedRetired(first, true)) {
            receipt.record("controller_cleanup_reported_retired", generation: first, request: request.request,
                           detail: "true")
        }
        receipt.record("matching_generation_retirement_observed", generation: first,
                       request: request.request, detail: firstRetired ? "retired" : "not_observed")
        XCTAssertTrue(firstRetired, "A returned stop disposition alone is not retirement evidence.")
        XCTAssertEqual(controller.attempts, 1, "This diagnostic permits exactly one launch attempt.")
        XCTAssertFalse(evidence.childEvidence().contains { $0["event"] as? String == "response_flushed" && $0["request_id"] as? String == submittedID })

        let childEvents = evidence.childEvidence().filter { $0["generation"] as? String == first.uuidString }
        XCTAssertEqual(childEvents.filter { $0["event"] as? String == "fixture_ready" }.count, 1)
        XCTAssertEqual(childEvents.filter { $0["event"] as? String == "request_consumed" && $0["request_id"] as? String == submittedID }.count, 1)
        XCTAssertEqual(childEvents.filter { $0["event"] as? String == "alarm_fired" }.count, 1)
        let firstFlushes = childEvents.filter { $0["event"] as? String == "response_flushed" && $0["request_id"] as? String == submittedID }
        XCTAssertTrue(firstFlushes.isEmpty, "The blocked exchange has no matching response flush.")
        let childTimes = ["fixture_ready", "request_consumed", "alarm_fired"].compactMap { event in
            childEvents.first { $0["event"] as? String == event }?["monotonic_ns"] as? NSNumber
        }.map(\.uint64Value)
        XCTAssertEqual(childTimes.count, 3, "Child readiness, request consumption, and alarm must each carry monotonic time.")
        XCTAssertTrue(zip(childTimes, childTimes.dropFirst()).allSatisfy { $0.0 <= $0.1 }, "Child event timestamps must preserve observed event order.")
        XCTAssertTrue(evidence.controllerEvidence().contains { $0["kind"] as? String == "controller_read_entry" && $0["generation"] as? String == first.uuidString })
        XCTAssertTrue(evidence.controllerEvidence().contains { $0["kind"] as? String == "controller_read_return" && $0["generation"] as? String == first.uuidString },
                      "A returned invocation should have a corresponding physical read return observation.")
        _ = firstOutcome.success // The blocked exchange result is recorded only as an observation; no replacement launch is permitted.
    }
}
