import Foundation

public struct ChildResult: Equatable {
    public let pid: Int32
    public let exitStatus: Int32
    public let stdoutPath: URL
    public let stderrPath: URL
    public let lifecycle: ChildLifecycleRecord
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
        let stdout = try FileHandle(forWritingTo: out)
        let stderr = try FileHandle(forWritingTo: err)
        let lifecycleController = ChildLifecycleController()
        lifecycleController.installSignalHandlers()
        defer { lifecycleController.removeSignalHandlers() }
        let pid: Int32
        do {
            pid = try lifecycleController.launch(
                executableURL: config.pythonExecutable,
                arguments: ["-m", "gate0.feasibility.macos_stage_b_worker", "--config", configPath.path],
                environment: config.sanitizedEnvironment,
                // Safe-path rule: the worker's CWD is the run's output root, never
                // the repository, so a CWD-relative module can never shadow a
                // governed `gate0.*` module.  Combined with PYTHONSAFEPATH=1 in
                // `sanitizedEnvironment`, the executed source is the declared one.
                currentDirectoryURL: config.outputRoot,
                standardOutput: stdout,
                standardError: stderr)
        } catch let error as ChildLifecycleError {
            throw ChildLauncherError.launchFailure(error.description)
        } catch {
            throw ChildLauncherError.launchFailure(String(describing: error))
        }
        let lifecycle: ChildLifecycleRecord
        do { lifecycle = try lifecycleController.waitForCompletion() }
        catch { throw ChildLauncherError.launchFailure(String(describing: error)) }
        let result = ChildResult(pid: pid, exitStatus: lifecycle.exitStatus ?? -1,
                                 stdoutPath: out, stderrPath: err, lifecycle: lifecycle)
        if result.exitStatus != 0 { throw ChildLauncherError.nonZeroExit(result.exitStatus) }
        return result
    }
}
