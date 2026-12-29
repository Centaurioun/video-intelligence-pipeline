import Foundation

private let developmentPythonCandidates = [
    "bin/python3", "bin/python", "bin/python3.14", "bin/python3.13",
    "bin/python3.12", "bin/python3.11", "python3", "python",
]

private func isRegularFile(atPath path: String, fileManager: FileManager) -> Bool {
    guard let attributes = try? fileManager.attributesOfItem(atPath: path) else { return false }
    return (attributes[.type] as? FileAttributeType) == .typeRegular
}

private func isRegularExecutableFile(atPath path: String, fileManager: FileManager) -> Bool {
    isRegularFile(atPath: path, fileManager: fileManager) && fileManager.isExecutableFile(atPath: path)
}

private func isStrictlyContained(_ candidate: URL, within root: URL) -> Bool {
    let rootComponents = root.pathComponents
    let candidateComponents = candidate.pathComponents
    guard candidateComponents.count > rootComponents.count else { return false }
    return Array(candidateComponents.prefix(rootComponents.count)) == rootComponents
}

private func isWithinOrEqual(_ candidate: URL, root: URL) -> Bool {
    let rootComponents = root.pathComponents
    let candidateComponents = candidate.pathComponents
    guard candidateComponents.count >= rootComponents.count else { return false }
    return Array(candidateComponents.prefix(rootComponents.count)) == rootComponents
}

private func isPythonVirtualEnvironmentRoot(_ root: URL, fileManager: FileManager) -> Bool {
    let configPath = root.appendingPathComponent("pyvenv.cfg").path
    return isRegularFile(atPath: configPath, fileManager: fileManager)
}

private func resolvedPythonCandidate(
    _ candidate: String,
    in selectedRoot: URL,
    isVirtualEnvironment: Bool,
    fileManager: FileManager
) -> String? {
    let candidateURL = selectedRoot.appendingPathComponent(candidate).standardizedFileURL
    guard isStrictlyContained(candidateURL, within: selectedRoot),
          fileManager.fileExists(atPath: candidateURL.path) else { return nil }
    let resolvedParent = candidateURL.deletingLastPathComponent().standardizedFileURL.resolvingSymlinksInPath()
    guard isWithinOrEqual(resolvedParent, root: selectedRoot) else { return nil }
    let resolvedTarget = candidateURL.resolvingSymlinksInPath()
    guard isRegularExecutableFile(atPath: resolvedTarget.path, fileManager: fileManager) else { return nil }
    if isVirtualEnvironment {
        return candidateURL.path
    }
    guard isStrictlyContained(resolvedTarget, within: selectedRoot) else { return nil }
    return resolvedTarget.path
}

func resolveDevelopmentPythonExecutable(_ selectedPath: String) throws -> String {
    let fileManager = FileManager.default
    var isDirectory: ObjCBool = false
    guard fileManager.fileExists(atPath: selectedPath, isDirectory: &isDirectory), isDirectory.boolValue else {
        return selectedPath
    }

    let selectedRoot = URL(fileURLWithPath: selectedPath, isDirectory: true)
        .standardizedFileURL.resolvingSymlinksInPath()
    let isVirtualEnvironment = isPythonVirtualEnvironmentRoot(selectedRoot, fileManager: fileManager)
    for candidate in developmentPythonCandidates {
        if let executable = resolvedPythonCandidate(
            candidate,
            in: selectedRoot,
            isVirtualEnvironment: isVirtualEnvironment,
            fileManager: fileManager
        ) {
            return executable
        }
    }
    throw BridgeError.invalidPythonEnvironment(
        "No executable Python interpreter was found inside '\(selectedRoot.lastPathComponent)'."
    )
}

func validateDevelopmentPythonEnvironmentDirectory(_ url: URL) throws -> String {
    let fileManager = FileManager.default
    var isDirectory: ObjCBool = false
    let path = url.standardizedFileURL.path
    guard fileManager.fileExists(atPath: path, isDirectory: &isDirectory), isDirectory.boolValue else {
        throw BridgeError.invalidPythonEnvironment(
            "'\(url.lastPathComponent)' is not an accessible Python environment folder."
        )
    }
    return try resolveDevelopmentPythonExecutable(path)
}
