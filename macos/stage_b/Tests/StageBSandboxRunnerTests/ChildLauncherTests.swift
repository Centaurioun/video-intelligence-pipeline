import XCTest
@testable import StageBSandboxRunner

final class ChildLauncherTests: XCTestCase {
    func testLaunchExposesMeasuredLifecycleEvidence() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let configPath = root.appendingPathComponent("config.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let executable = root.appendingPathComponent("fake-python")
        try Data("#!/bin/sh\nexit 0\n".utf8).write(to: executable)
        try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: executable.path)
        let configJSON: [String: Any] = [
            "run_id": "test", "repo_root": "/", "python_executable": executable.path,
            "model_root": "/", "synthetic_root": "/", "synthetic_media": "/",
            "ffmpeg_path": "/bin/sh", "ffprobe_path": "/bin/sh", "output_root": root.path,
            "deny_root": "/", "worker_receipt": root.appendingPathComponent("worker.json").path,
            "runner_attestation": root.appendingPathComponent("attestation.json").path,
            "loopback_port": 39001, "proxy_port": 39002, "expected_weights_sha256": NSNull(),
            "execution_mode": "STAGE_A_AND_STAGE_B"
        ]
        let configData = try JSONSerialization.data(withJSONObject: configJSON)
        try configData.write(to: configPath)
        let config = try RunnerConfig(path: configPath)
        let result = try ChildLauncher.launch(config: config, configPath: configPath)
        XCTAssertNotNil(result.lifecycle.childPID)
        XCTAssertEqual(result.lifecycle.exitStatus, 0)
        XCTAssertEqual(result.lifecycle.terminationReason, .completed)
        XCTAssertTrue(result.lifecycle.graceful)
        XCTAssertFalse(result.lifecycle.forced)
        XCTAssertFalse(result.lifecycle.postCleanupAlive)
    }

    func testAttestationHashAndSortedEnvironmentKeys() throws {
        let tmp = FileManager.default.temporaryDirectory
        let lifecycle = ChildLifecycleRecord(childPID: 7, exitStatus: 0, terminationReason: .completed,
                                              graceful: true, forced: false, cleanupDurationMilliseconds: 0,
                                              postCleanupAlive: false)
        let child = ChildResult(pid: 7, exitStatus: 0, stdoutPath: tmp.appendingPathComponent("o"), stderrPath: tmp.appendingPathComponent("e"), lifecycle: lifecycle)
        let a = RunnerAttestation(bundleIdentifier: "b", executableURL: URL(fileURLWithPath: "/bin/echo"), configData: Data("{}".utf8), child: child, environment: ["Z":"1", "A":"2"])
        XCTAssertEqual(a.environmentKeys, ["A", "Z"]); XCTAssertEqual(a.configDigest.count, 64); XCTAssertEqual(a.childPID, 7)
    }
}
