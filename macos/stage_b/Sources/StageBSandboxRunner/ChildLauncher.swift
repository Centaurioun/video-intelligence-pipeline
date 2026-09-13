import Foundation

public struct ChildResult: Equatable {
    public let pid: Int32
    public let exitStatus: Int32
    public let stdoutPath: URL
    public let stderrPath: URL
}

public enum ChildLauncherError: Error { case nonZeroExit(Int32), launchFailure(String) }

public enum ChildLauncher {
    public static func launch(config: RunnerConfig, configPath: URL, fileManager: FileManager = .default) throws -> ChildResult {
        try config.validate(fileManager: fileManager)
        try fileManager.createDirectory(at: config.outputRoot, withIntermediateDirectories: true)
        for dir in ["cache", "hf-home", "tmp"] { try fileManager.createDirectory(at: config.outputRoot.appendingPathComponent(dir), withIntermediateDirectories: true) }
        let out = config.outputRoot.appendingPathComponent("runner.stdout.log")
        let err = config.outputRoot.appendingPathComponent("runner.stderr.log")
        fileManager.createFile(atPath: out.path, contents: nil); fileManager.createFile(atPath: err.path, contents: nil)
        let process = Process(); process.executableURL = config.pythonExecutable
        process.arguments = ["-m", "gate0.feasibility.macos_stage_b_worker", "--config", configPath.path]
        process.environment = config.sanitizedEnvironment
        process.standardOutput = try FileHandle(forWritingTo: out)
        process.standardError = try FileHandle(forWritingTo: err)
        do { try process.run() } catch { throw ChildLauncherError.launchFailure(error.localizedDescription) }
        let pid = process.processIdentifier; process.waitUntilExit()
        let result = ChildResult(pid: pid, exitStatus: process.terminationStatus, stdoutPath: out, stderrPath: err)
        if result.exitStatus != 0 { throw ChildLauncherError.nonZeroExit(result.exitStatus) }
        return result
    }
}
