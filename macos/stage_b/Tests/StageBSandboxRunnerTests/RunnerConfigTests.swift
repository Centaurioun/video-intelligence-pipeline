import XCTest
@testable import StageBSandboxRunner

final class RunnerConfigTests: XCTestCase {
    private func fixture() throws -> (Data, URL) {
        let fm = FileManager.default; let root = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString); try fm.createDirectory(at: root, withIntermediateDirectories: true)
        for name in ["repo/src", "model", "synthetic", "deny"] { try fm.createDirectory(at: root.appendingPathComponent(name), withIntermediateDirectories: true) }
        for name in ["python", "media", "ffmpeg", "ffprobe"] { fm.createFile(atPath: root.appendingPathComponent(name).path, contents: Data()) }
        let o = root.appendingPathComponent("out"); try fm.createDirectory(at: o, withIntermediateDirectories: true)
        let dict: [String: Any] = ["run_id":"r1", "repo_root":root.appendingPathComponent("repo").path, "python_executable":root.appendingPathComponent("python").path, "model_root":root.appendingPathComponent("model").path, "synthetic_root":root.appendingPathComponent("synthetic").path, "synthetic_media":root.appendingPathComponent("media").path, "ffmpeg_path":root.appendingPathComponent("ffmpeg").path, "ffprobe_path":root.appendingPathComponent("ffprobe").path, "output_root":o.path, "deny_root":root.appendingPathComponent("deny").path, "worker_receipt":o.appendingPathComponent("worker.json").path, "runner_attestation":o.appendingPathComponent("runner.json").path, "loopback_port":18080, "proxy_port":18081, "expected_weights_sha256":""]
        return (try JSONSerialization.data(withJSONObject: dict), root)
    }
    func testAcceptsCanonicalConfigAndBuildsAllowlist() throws { let (data, _) = try fixture(); let c = try RunnerConfig(jsonData: data); XCTAssertTrue(c.repoRoot.isFileURL); XCTAssertTrue(c.outputRoot.isFileURL); XCTAssertEqual(c.sanitizedEnvironment["PATH"], "/usr/bin:/bin"); XCTAssertEqual(c.sanitizedEnvironment["PYTHONDONTWRITEBYTECODE"], "1"); XCTAssertNil(c.sanitizedEnvironment["HTTP_PROXY"]); XCTAssertEqual(c.sanitizedEnvironment.keys.count, 14) }
    func testRejectsRelativePath() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["repo_root"] = "relative"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }
    func testRejectsOutputOutsideRoot() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["worker_receipt"] = "/tmp/other.json"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }
    func testRejectsMissingInput() throws { var (data, _) = try fixture(); var x = try JSONSerialization.jsonObject(with: data) as! [String: Any]; x["ffmpeg_path"] = "/tmp/no-such-stage-b-tool"; data = try JSONSerialization.data(withJSONObject: x); XCTAssertThrowsError(try RunnerConfig(jsonData: data)) }
}
