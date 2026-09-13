import XCTest
@testable import StageBSandboxRunner

final class ChildLauncherTests: XCTestCase {
    func testAttestationHashAndSortedEnvironmentKeys() throws {
        let tmp = FileManager.default.temporaryDirectory; let child = ChildResult(pid: 7, exitStatus: 0, stdoutPath: tmp.appendingPathComponent("o"), stderrPath: tmp.appendingPathComponent("e"))
        let a = RunnerAttestation(bundleIdentifier: "b", executableURL: URL(fileURLWithPath: "/bin/echo"), configData: Data("{}".utf8), child: child, environment: ["Z":"1", "A":"2"])
        XCTAssertEqual(a.environmentKeys, ["A", "Z"]); XCTAssertEqual(a.configDigest.count, 64); XCTAssertEqual(a.childPID, 7)
    }
}
