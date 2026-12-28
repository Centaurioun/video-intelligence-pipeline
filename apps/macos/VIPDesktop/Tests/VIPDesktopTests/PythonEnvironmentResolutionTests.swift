import Foundation
import XCTest
@testable import VIPDesktop

final class PythonEnvironmentResolutionTests: XCTestCase {
    private func withTempWorkspace(
        _ prefix: String,
        body: (URL, URL) throws -> Void
    ) throws {
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("\(prefix)-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        let outside = root.appendingPathComponent("outside", isDirectory: true)
        try FileManager.default.createDirectory(at: outside, withIntermediateDirectories: true)
        try body(root, outside)
    }

    private func writeScript(at url: URL, executable: Bool) throws {
        try Data("#!/bin/sh\nexit 0\n".utf8).write(to: url)
        let mode = executable ? 0o755 : 0o644
        try FileManager.default.setAttributes([.posixPermissions: mode], ofItemAtPath: url.path)
    }

    private func createSymlinkedVenv(
        at env: URL,
        target: URL,
        home: String
    ) throws {
        let bin = env.appendingPathComponent("bin", isDirectory: true)
        try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
        try Data("home = \(home)\n".utf8).write(to: env.appendingPathComponent("pyvenv.cfg"))
        try FileManager.default.createSymbolicLink(
            at: bin.appendingPathComponent("python3"),
            withDestinationURL: target
        )
    }

    private func assertInvalidPythonEnvironment(
        _ path: String,
        file: StaticString = #filePath,
        line: UInt = #line
    ) {
        XCTAssertThrowsError(try resolveDevelopmentPythonExecutable(path), file: file, line: line) { error in
            if case BridgeError.invalidPythonEnvironment(let detail) = error {
                XCTAssertFalse(detail.isEmpty, file: file, line: line)
            } else {
                XCTFail("Expected BridgeError.invalidPythonEnvironment, got \(error)", file: file, line: line)
            }
        }
    }

    func testDevelopmentLauncherResolvesSymlinkedVirtualEnvironmentLexically() throws {
        try withTempWorkspace("vip-python-venv") { root, outside in
            let basePython = outside.appendingPathComponent("python3.12")
            try writeScript(at: basePython, executable: true)

            let env = root.appendingPathComponent("venv", isDirectory: true)
            try createSymlinkedVenv(at: env, target: basePython, home: outside.path)

            var settings = BridgeStartupSettings(pythonPath: env.path, projectRoot: root.path)
            settings.developmentRuntimeOverride = true
            let configuration = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:])

            let expected = env.standardizedFileURL.resolvingSymlinksInPath()
                .appendingPathComponent("bin/python3").path
            XCTAssertEqual(configuration.executable, expected)
        }
    }

    func testDevelopmentLauncherRejectsBrokenAndNonExecutableVenvSymlinksWithDedicatedError() throws {
        try withTempWorkspace("vip-python-invalid") { root, outside in
            let brokenVenv = root.appendingPathComponent("broken-venv", isDirectory: true)
            try createSymlinkedVenv(
                at: brokenVenv,
                target: outside.appendingPathComponent("missing-python3"),
                home: "/nonexistent"
            )
            assertInvalidPythonEnvironment(brokenVenv.path)

            let nonExecTarget = outside.appendingPathComponent("python3-nonexec")
            try writeScript(at: nonExecTarget, executable: false)
            let nonExecVenv = root.appendingPathComponent("nonexec-venv", isDirectory: true)
            try createSymlinkedVenv(at: nonExecVenv, target: nonExecTarget, home: outside.path)
            assertInvalidPythonEnvironment(nonExecVenv.path)
        }
    }

    func testDevelopmentLauncherRejectsEscapingBinAndNonVenvSymlinksWithDedicatedError() throws {
        try withTempWorkspace("vip-python-escape") { root, outside in
            let outsideBin = outside.appendingPathComponent("bin", isDirectory: true)
            try FileManager.default.createDirectory(at: outsideBin, withIntermediateDirectories: true)
            let outsideExec = outsideBin.appendingPathComponent("python3")
            try writeScript(at: outsideExec, executable: true)

            let escapingBinVenv = root.appendingPathComponent("escaping-bin-venv", isDirectory: true)
            try FileManager.default.createDirectory(at: escapingBinVenv, withIntermediateDirectories: true)
            try Data("home = \(outsideBin.path)\n".utf8).write(to: escapingBinVenv.appendingPathComponent("pyvenv.cfg"))
            try FileManager.default.createSymbolicLink(
                at: escapingBinVenv.appendingPathComponent("bin"),
                withDestinationURL: outsideBin
            )
            assertInvalidPythonEnvironment(escapingBinVenv.path)

            let escapingEnv = root.appendingPathComponent("nonvenv-escaping", isDirectory: true)
            try FileManager.default.createDirectory(at: escapingEnv.appendingPathComponent("bin"), withIntermediateDirectories: true)
            try FileManager.default.createSymbolicLink(
                at: escapingEnv.appendingPathComponent("bin/python3"),
                withDestinationURL: outsideExec
            )
            assertInvalidPythonEnvironment(escapingEnv.path)
        }
    }
}
