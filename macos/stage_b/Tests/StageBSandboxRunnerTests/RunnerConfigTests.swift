import XCTest
@testable import StageBSandboxRunner

/// A FileManager that records every path it stats, so mode-sensitive validation
/// can be proven not to touch Stage-A-only resources.
final class CountingFileManager: FileManager {
    private(set) var checked: [String] = []
    override func fileExists(atPath path: String) -> Bool {
        checked.append(path)
        return super.fileExists(atPath: path)
    }
}

final class RunnerConfigTests: XCTestCase {
    private func fixture() throws -> (Data, URL) {
        let fm = FileManager.default; let root = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString); try fm.createDirectory(at: root, withIntermediateDirectories: true)
        for name in ["repo/src", "model", "synthetic", "deny"] { try fm.createDirectory(at: root.appendingPathComponent(name), withIntermediateDirectories: true) }
        for name in ["python", "media", "ffmpeg", "ffprobe"] { fm.createFile(atPath: root.appendingPathComponent(name).path, contents: Data()) }
        let o = root.appendingPathComponent("out"); try fm.createDirectory(at: o, withIntermediateDirectories: true)
        let dict: [String: Any] = ["run_id":"r1", "repo_root":root.appendingPathComponent("repo").path, "python_executable":root.appendingPathComponent("python").path, "model_root":root.appendingPathComponent("model").path, "synthetic_root":root.appendingPathComponent("synthetic").path, "synthetic_media":root.appendingPathComponent("media").path, "ffmpeg_path":root.appendingPathComponent("ffmpeg").path, "ffprobe_path":root.appendingPathComponent("ffprobe").path, "output_root":o.path, "deny_root":root.appendingPathComponent("deny").path, "worker_receipt":o.appendingPathComponent("worker.json").path, "runner_attestation":o.appendingPathComponent("runner.json").path, "loopback_port":18080, "proxy_port":18081, "expected_weights_sha256":"", "execution_mode":"STAGE_A_AND_STAGE_B"]
        return (try JSONSerialization.data(withJSONObject: dict), root)
    }

    /// Build a config payload from the canonical fixture with key overrides.
    private func configData(_ overrides: [String: Any]) throws -> Data {
        let (data, _) = try fixture()
        var object = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        for (key, value) in overrides { object[key] = value }
        return try JSONSerialization.data(withJSONObject: object)
    }

    func testAcceptsCanonicalConfigAndBuildsAllowlist() throws { let (data, _) = try fixture(); let c = try RunnerConfig(jsonData: data); XCTAssertTrue(c.repoRoot.isFileURL); XCTAssertTrue(c.outputRoot.isFileURL); XCTAssertEqual(c.sanitizedEnvironment["PATH"], "/usr/bin:/bin"); XCTAssertEqual(c.sanitizedEnvironment["PYTHONDONTWRITEBYTECODE"], "1"); XCTAssertNil(c.sanitizedEnvironment["HTTP_PROXY"]); XCTAssertEqual(c.sanitizedEnvironment["PYTHONSAFEPATH"], "1"); XCTAssertEqual(c.sanitizedEnvironment.keys.count, 16) }
    func testRejectsRelativePath() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["repo_root"] = "relative"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }
    func testRejectsOutputOutsideRoot() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["worker_receipt"] = "/tmp/other.json"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }
    func testRejectsMissingInput() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["ffmpeg_path"] = "/tmp/no-such-stage-b-tool"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }

    // MARK: - Task 3: Mode A -- execution_mode is required and closed

    func testExecutionModeIsRequiredAndClosed() throws {
        let (base, _) = try fixture()
        var object = try JSONSerialization.jsonObject(with: base) as! [String: Any]
        object.removeValue(forKey: "execution_mode")
        let stripped = try JSONSerialization.data(withJSONObject: object)
        XCTAssertThrowsError(try RunnerConfig(jsonData: stripped)) { error in
            XCTAssertEqual(error as? RunnerConfigError, .unknownField)
        }
        XCTAssertThrowsError(try RunnerConfig(jsonData: try configData(["execution_mode": "SOMETHING_ELSE"]))) { error in
            XCTAssertEqual(error as? RunnerConfigError, .invalidExecutionMode)
        }
        let ok = try RunnerConfig(jsonData: try configData(["execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY"]))
        XCTAssertEqual(ok.executionMode, .stageBNetworkEvidenceOnly)
    }

    func testNetworkOnlyModeValidatesWithAbsentStageAOnlyPaths() throws {
        let data = try configData([
            "execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY",
            "model_root": "/nonexistent/model", "synthetic_root": "/nonexistent/synthetic",
            "synthetic_media": "/nonexistent/media.mp4", "ffmpeg_path": "/nonexistent/ffmpeg",
            "ffprobe_path": "/nonexistent/ffprobe"])
        XCTAssertNoThrow(try RunnerConfig(jsonData: data).validate(fileManager: CountingFileManager()))
    }

    func testNetworkOnlyModeNeverStatsStageAOnlyPaths() throws {
        let spy = CountingFileManager()
        let data = try configData(["execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY",
                                   "model_root": "/nonexistent/model",
                                   "ffmpeg_path": "/nonexistent/ffmpeg"])
        try RunnerConfig(jsonData: data).validate(fileManager: spy)
        XCTAssertFalse(spy.checked.contains("/nonexistent/model"))
        XCTAssertFalse(spy.checked.contains("/nonexistent/ffmpeg"))
    }

    func testStageAAndStageBModeStillRejectsMissingStageAPrerequisites() throws {
        let data = try configData(["execution_mode": "STAGE_A_AND_STAGE_B",
                                   "model_root": "/nonexistent/model"])
        XCTAssertThrowsError(try RunnerConfig(jsonData: data).validate(fileManager: CountingFileManager())) { error in
            XCTAssertEqual(error as? RunnerConfigError, .missingPath("/nonexistent/model"))
        }
    }
}
