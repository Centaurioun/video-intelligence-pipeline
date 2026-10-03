import Foundation

do {
    guard CommandLine.arguments.count == 2 else { throw NSError(domain: "StageBSandboxRunner", code: 2, userInfo: [NSLocalizedDescriptionKey: "one config path is required"]) }
    let configPath = URL(fileURLWithPath: CommandLine.arguments[1]); let config = try RunnerConfig(path: configPath)
    let child = try ChildLauncher.launch(config: config, configPath: configPath)
    let executable = URL(fileURLWithPath: CommandLine.arguments[0])
    let attestation = RunnerAttestation(bundleIdentifier: "com.centaurioun.video.stageb", executableURL: executable, configData: try Data(contentsOf: configPath), child: child, environment: config.sanitizedEnvironment)
    try attestation.write(to: config.runnerAttestation)
} catch { fputs("Stage-B runner failed: \(error)\n", stderr); exit(1) }
