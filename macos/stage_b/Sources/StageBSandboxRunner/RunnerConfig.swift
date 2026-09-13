import Foundation

public struct RunnerConfig: Codable, Equatable {
    public let runID: String
    public let repoRoot: URL
    public let pythonExecutable: URL
    public let modelRoot: URL
    public let syntheticRoot: URL
    public let syntheticMedia: URL
    public let ffmpegPath: URL
    public let ffprobePath: URL
    public let outputRoot: URL
    public let denyRoot: URL
    public let workerReceipt: URL
    public let runnerAttestation: URL
    public let loopbackPort: Int
    public let proxyPort: Int

    enum CodingKeys: String, CodingKey, CaseIterable {
        case runID = "run_id", repoRoot = "repo_root", pythonExecutable = "python_executable"
        case modelRoot = "model_root", syntheticRoot = "synthetic_root", syntheticMedia = "synthetic_media"
        case ffmpegPath = "ffmpeg_path", ffprobePath = "ffprobe_path", outputRoot = "output_root"
        case denyRoot = "deny_root", workerReceipt = "worker_receipt", runnerAttestation = "runner_attestation"
        case loopbackPort = "loopback_port", proxyPort = "proxy_port"
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        let supplied = Set(container.allKeys.map(\.stringValue))
        let expected = Set(CodingKeys.allCases.map(\.stringValue))
        guard supplied == expected else { throw RunnerConfigError.unknownField }
        runID = try container.decode(String.self, forKey: .runID)
        repoRoot = try container.decode(URL.self, forKey: .repoRoot); pythonExecutable = try container.decode(URL.self, forKey: .pythonExecutable)
        modelRoot = try container.decode(URL.self, forKey: .modelRoot); syntheticRoot = try container.decode(URL.self, forKey: .syntheticRoot)
        syntheticMedia = try container.decode(URL.self, forKey: .syntheticMedia); ffmpegPath = try container.decode(URL.self, forKey: .ffmpegPath)
        ffprobePath = try container.decode(URL.self, forKey: .ffprobePath); outputRoot = try container.decode(URL.self, forKey: .outputRoot)
        denyRoot = try container.decode(URL.self, forKey: .denyRoot); workerReceipt = try container.decode(URL.self, forKey: .workerReceipt)
        runnerAttestation = try container.decode(URL.self, forKey: .runnerAttestation); loopbackPort = try container.decode(Int.self, forKey: .loopbackPort)
        proxyPort = try container.decode(Int.self, forKey: .proxyPort)
    }

    public init(jsonData: Data, fileManager: FileManager = .default) throws {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .useDefaultKeys
        self = try decoder.decode(Self.self, from: jsonData)
        try validate(fileManager: fileManager)
    }

    public init(path: URL, fileManager: FileManager = .default) throws {
        try self.init(jsonData: Data(contentsOf: path), fileManager: fileManager)
    }

    public func validate(fileManager: FileManager = .default) throws {
        guard !runID.isEmpty, !runID.contains("/"), !runID.contains("\\") else { throw RunnerConfigError.invalidRunID }
        let paths = [repoRoot, pythonExecutable, modelRoot, syntheticRoot, syntheticMedia, ffmpegPath, ffprobePath, outputRoot, denyRoot, workerReceipt, runnerAttestation]
        guard paths.allSatisfy({ $0.path.hasPrefix("/") && !$0.path.isEmpty }) else { throw RunnerConfigError.relativePath }
        for path in [repoRoot, pythonExecutable, modelRoot, syntheticRoot, syntheticMedia, ffmpegPath, ffprobePath, denyRoot] where !fileManager.fileExists(atPath: path.path) {
            throw RunnerConfigError.missingPath(path.path)
        }
        guard loopbackPort > 0 && loopbackPort < 65536 && proxyPort > 0 && proxyPort < 65536 else { throw RunnerConfigError.invalidPort }
        guard isWithin(workerReceipt, root: outputRoot), isWithin(runnerAttestation, root: outputRoot) else { throw RunnerConfigError.outputOutsideRoot }
    }

    public var sanitizedEnvironment: [String: String] {
        ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1", "PYTHONPATH": repoRoot.appendingPathComponent("src").path,
         "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false",
         "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1",
         "XDG_CACHE_HOME": outputRoot.appendingPathComponent("cache").path,
         "HF_HOME": outputRoot.appendingPathComponent("hf-home").path, "TMPDIR": outputRoot.appendingPathComponent("tmp").path,
         "VIP_STAGE_B_RUN_ID": runID]
    }

    private func isWithin(_ candidate: URL, root: URL) -> Bool {
        let rootPath = root.standardizedFileURL.path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        let candidatePath = candidate.standardizedFileURL.path.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        return candidatePath == rootPath || candidatePath.hasPrefix(rootPath + "/")
    }
}

public enum RunnerConfigError: Error, Equatable {
    case invalidRunID, relativePath, outputOutsideRoot, invalidPort, missingPath(String), unknownField
}
